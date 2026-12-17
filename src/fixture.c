/* Model of two synchronous offline game calls, compiled only by the test suite.
   Real game targets and registrations are excluded from this module. */
#define SG_TEST
#include "ghost.c"
static _Alignas(16) BYTE roots[0x8000],sys[256],table[32],node[48],info[32],
    settings[1024],params[32],actor[32],nonprivate[32],loc[512],incoming[0x54];
static BYTE *stage;
static Ptr entries[2];
static int scripted[32],length,draws,stores,starts,skip_copy,alter_once,skip_apply;
static void put(void *dest,unsigned off,Ptr value) { memcpy((BYTE*)dest+off,&value,8); }
static void number(void *dest,unsigned off,int value){memcpy((BYTE*)dest+off,&value,4);}
static int draw_native(void) {
    int n=draws++;
    if(alter_once){number(stage,0x14,31);alter_once=0;}
    return length ? scripted[n%length] : -1;
}
static Ptr fixture_store(void *dst,uint32_t slot,const void *source) {
    stores++;
    if(slot<3 && !skip_copy) memcpy((BYTE*)dst+0x30+slot*0x84,source,0x54);
    return 927;
}
static unsigned char fixture_prepare(void *self,void *ctx,unsigned char cfg) {
    (void)self;(void)ctx;
    starts++;
    if(cfg && !skip_apply) memcpy(settings+0x198,stage+0x14,4);
    return 19;
}
#define EX __declspec(dllexport)
EX int FixtureInit(int arena,int side) {
    if(side<0 || side>2) return 0;
    store_original=fixture_store;
    prepare_original=fixture_prepare;
    stage=HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,32);
    if(!stage) return 0;
    _Static_assert(SG_SELECTION>SG_OWNER && SG_SELECTION-SG_OWNER+8<=sizeof roots,"Adjust fixture roots for this build");
    image=(Ptr)roots-SG_OWNER;
    put(roots,0,(Ptr)sys);
    put(roots,SG_SELECTION-SG_OWNER,(Ptr)params);
    put(sys,0x28,(Ptr)loc);put(sys,0x50,(Ptr)sys);put(sys,0x58,1);
    put(sys,0x60,(Ptr)table);put(sys,0x78,1);number(sys,0x88,1);
    put(table,16,(Ptr)node);put(table,24,(Ptr)node);
    number(node,16,1);put(node,24,(Ptr)info);put(info,8,(Ptr)settings);
    number(settings,0x198,arena);
    incoming[0]=1;incoming[2]=1;
    Ghost g={1,5};
    memcpy(incoming+0x4c,&g,sizeof g);
    memcpy(loc+0x1e0,&g,sizeof g);
    memcpy(settings+0x30+side*0x84,incoming,0x54);
    entries[0]=(Ptr)actor;entries[1]=(Ptr)stage;
    put(params,0,(Ptr)entries);put(params,8,(Ptr)(entries+2));
    number(actor,8,0);actor[0x18]=(BYTE)side;
    number(stage,8,1);number(stage,0x14,arena);
    return 1;
}
EX void AddDraw(int id){ if(length<32) scripted[length++]=id; }
EX void Target(int index) { Ghost g={1,index};memcpy(loc+0x1e0,&g,sizeof g); }
EX int Commit(int index,int slot,int isGhost){
    Ghost g={1,index};
    memcpy(incoming+0x4c,&g,sizeof g);
    return (int)commit_opponent(isGhost ? image+SG_GHOST_COMMITTED : 0,settings,slot,incoming);
}
EX int PrepareFixture(int mode){
    Ptr who=mode==2?0:mode==0?image+SG_GHOST_REPLAY:image+SG_GHOST_PREPARE;
    return next_battle(who,NULL,NULL,mode==1 || mode==2);
}
EX void Fault(int which) {
    if(which==1) skip_copy=1;
    if(which==2) {memcpy(nonprivate,stage,32);stage=nonprivate;entries[1]=(Ptr)stage;}
    if(which==3) alter_once=1;
    if(which==4) number(stage,0x14,31);
    if(which==5) skip_apply=1;
}
EX int GetCount(int which) {return which==0?stores:which==1?starts:draws;}
EX int Current(void){int v;memcpy(&v,settings+0x198,4);return v;}
