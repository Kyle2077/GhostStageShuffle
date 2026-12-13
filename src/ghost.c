/* Local Super Ghost Battle on Steam build 26651490.
   Only the successful opponent store can permit a redraw. No input handling. */
#include "../ghost_common.h"

enum {
    SLOT_COPY = 0x5a8e610, GHOST_COMMITTED = 0x5c6b0f0,
    NEXT_BATTLE = 0x5c7a750, GHOST_PREPARE = 0x5c6b176, GHOST_REPLAY = 0x5c6aee1,
    PICKER = 0x5ba25b0, STAGES = 0x9bdd290, VS_OPTIONS = 0x859d148
};
typedef Ptr (*Store)(void *,uint32_t,const void *);
typedef unsigned char (*Prepare)(void *,void *,unsigned char);
static Store store_original;
static Prepare prepare_original;

/* A single synchronous result passes through both calls from the same controller.
   A separate thread cannot consume this result. No UObject references are retained. */
typedef struct {
    Ptr battle;
    Ghost old, selected;
    uint32_t slot;
    int valid;
} Change;
static _Thread_local Change committed;
static _Thread_local int drawing;
static volatile LONG ready;

#ifdef SG_TEST
static int draw_native(void);
#else
typedef int32_t (*StagePicker)(void *,const void *);
static int draw_native(void) {
    Ptr deck,table,method,catalog,game;
    if(!ptr(image+STAGES,&deck) || !ptr(deck,&table) || !ptr(table+0x18,&method) ||
       !ptr(image+0x9bd9f18,&catalog) || !ptr(image+0x9bdc510,&game)) return -1;
    /* Use the same receiver and read-only option bytes as VS action 25. */
    return ((StagePicker)(image+PICKER))((void*)deck,(const void*)(image+VS_OPTIONS));
}
#endif

static int battle_stage(int id) {
    /* Secondary filter checked against the shipped name table. The game's own
       picker decides eligibility. This list is never used as a random pool. */
    switch(id) {
        case 0: case 1: case 4: case 5: case 7: case 9: case 11: case 13:
        case 21: case 23: case 25: case 27: case 28: case 29: case 30:
        case 31: case 32: case 33: case 34: case 35: case 37: case 45:
        case 46: case 47: case 48: return 1;
        default: return 0;
    }
}

static int draw_other(int current) {
    /* Avoid a loop if there is only one eligible arena. No session quota. */
    for(int attempt=0;attempt<16;attempt++) {
        int id=draw_native();
        if(!battle_stage(id)) return -1;
        if(id!=current) return id;
    }
    return -1;
}

static Ptr commit_opponent(Ptr caller,void *settings,uint32_t slot,const void *src) {
    if(caller!=image+GHOST_COMMITTED || !ready)
        return store_original(settings,slot,src);
    committed=(Change){0};
    Ghost before={0}, requested={0}, after={0};
    Ptr field=(Ptr)settings+0x30+slot*0x84+0x4c;
    int known=slot<3 && settings && src && GET(field,before) &&
        GET((Ptr)src+0x4c,requested) && plausible(before) && plausible(requested);
    /* Never substitute or suppress the actual opponent update. */
    Ptr ret=store_original(settings,slot,src);
    if(!known || !GET(field,after) || !same(after,requested)) {
        event("commit_unverified",-1,-1);
    } else if(same(before,after)) {
        event("same_ghost",-1,-1);
    } else {
        committed=(Change){(Ptr)settings,before,after,slot,1};
        event("opponent_committed",-1,-1);
    }
    return ret;
}

static int matches(const View *v,const Change *change) {
    return v->battle==change->battle && (uint32_t)v->slot==change->slot &&
        same(v->ghost,change->selected) && same(v->target,change->selected) &&
        !same(v->ghost,change->old) && v->stage==v->pending && battle_stage(v->stage);
}

static int request_stage(const Change *change) {
#ifndef SG_PORTABLE
    if(!offline()) {event("offline_unconfirmed",-1,-1);return -1;}
#endif
    View v={0},check={0};
    if(!view(&v,1) || !matches(&v,change)) {
        event("context_unverified",v.stage,v.pending);return -1;
    }
#ifdef SG_PORTABLE
    event("stage_before",v.stage,v.pending);
#endif
    int dest=draw_other(v.stage);
    if(dest<0) {event("no_alternative",v.stage,v.pending);return -1;}
    if(!view(&check,1) || !matches(&check,change) || check.owner!=v.owner ||
       check.stageItem!=v.stageItem || check.stage!=v.stage) {
        event("context_changed",v.stage,v.pending);return -1;
    }
    volatile LONG *pending=(volatile LONG *)(v.stageItem+0x14);
    MEMORY_BASIC_INFORMATION page;
    if(VirtualQuery((void*)pending,&page,sizeof page)!=sizeof page ||
       page.State!=MEM_COMMIT || page.Protect!=PAGE_READWRITE || page.Type!=MEM_PRIVATE ||
       InterlockedCompareExchange(pending,dest,v.stage)!=v.stage) {
        event("pending_unavailable",v.stage,v.pending);return -1;
    }
    event("stage_requested",v.stage,dest);
    return dest;
}

static unsigned char next_battle(Ptr caller,void *self,void *ctx,unsigned char configure) {
    Change change=committed;
    committed=(Change){0}; /* consume even on a failed validation or another path */
    int requested=-1;
    if(ready && !drawing && caller==image+GHOST_PREPARE && configure==1) {
        if(change.valid) {
            drawing=1;
            requested=request_stage(&change);
            drawing=0;
        } else event("no_verified_commit",-1,-1);
    } else if(ready && caller==image+GHOST_REPLAY && !configure) {
#ifdef SG_PORTABLE
        View v={0};
        if(view(&v,1)) event("rematch_unchanged",v.stage,v.pending);
#else
        event("rematch_unchanged",-1,-1);
#endif
    }
    unsigned char result=prepare_original(self,ctx,configure);
    if(requested>=0) {
        View v={0};
        if(!view(&v,0) || v.battle!=change.battle) event("readback_unavailable",-1,-1);
        else event(v.stage==requested && v.pending==requested ?
                   "configuration_applied":"configuration_mismatch",v.stage,v.pending);
    }
    return result;
}

#ifndef SG_TEST
static Ptr on_store(void *settings,uint32_t slot,const void *src) {
    return commit_opponent((Ptr)__builtin_return_address(0),settings,slot,src);
}
static unsigned char on_prepare(void *self,void *ctx,unsigned char configure) {
    return next_battle((Ptr)__builtin_return_address(0),self,ctx,configure);
}

static int install_callbacks(void) {
    static const BYTE store_head[]={0x83,0xfa,0x03,0x73,0x45,0x41,0x0f,0x10,0x00};
    static const BYTE prep_head[]={0x40,0x53,0x55,0x41,0x54,0x41,0x56,0x41,0x57,0x48,0x83,0xec,0x40};
    static const BYTE pick_head[]={0x48,0x89,0x5c,0x24,0x20,0x55,0x56,0x41,0x55,0x41,0x56,0x41,0x57};
    HMODULE keep;
    void *store=(void*)(image+SLOT_COPY), *prep=(void*)(image+NEXT_BATTLE);
    if(memcmp(store,store_head,sizeof store_head) ||
       memcmp(prep,prep_head,sizeof prep_head) ||
       memcmp((void*)(image+PICKER),pick_head,sizeof pick_head) ||
       !GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,(LPCWSTR)&on_store,&keep) ||
       MH_Initialize()!=MH_OK) return 0;
    if(MH_CreateHook(store,(void*)&on_store,(void**)&store_original)!=MH_OK ||
       MH_CreateHook(prep,(void*)&on_prepare,(void**)&prepare_original)!=MH_OK ||
       MH_QueueEnableHook(store)!=MH_OK || MH_QueueEnableHook(prep)!=MH_OK ||
       MH_ApplyQueued()!=MH_OK) {
        MH_Uninitialize();
        return 0;
    }
    return 1;
}
#endif

#ifdef SG_PORTABLE
__declspec(dllexport) int StartShuffle(void *lua) {
#else
__declspec(dllexport) int D5Start(void *lua) {
#endif
    (void)lua;
    if(ready || logFile!=INVALID_HANDLE_VALUE) return 0;
#ifdef SG_PORTABLE
    open_session_log();
    event("starting",-1,-1);
#else
    logFile=CreateFileW(EVENT_FILE,GENERIC_WRITE,FILE_SHARE_READ,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if(logFile==INVALID_HANDLE_VALUE) return 0;
#endif
#ifndef SG_TEST
#ifdef SG_PORTABLE
    if(!buildOK()) {event("unsupported_build",-1,-1);return 0;}
#else
    if(!buildOK() || !offline()) {event("preflight_blocked",-1,-1);return 0;}
#endif
    image=(Ptr)GetModuleHandleW(NULL);
    if(!install_callbacks()) {event("callback_unavailable",-1,-1);return 0;}
#endif
    InterlockedExchange(&ready,1);
    event("ready",-1,-1);
    return 0;
}
