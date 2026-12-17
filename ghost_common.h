/* Shared Win64 game state readers and offline verification for D4 and D5. */
#pragma once
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <bcrypt.h>
#include "MinHook.h"
#include "local.h"

typedef uintptr_t Ptr;
typedef struct { int32_t type, index; } Ghost;
typedef struct {
    Ptr owner, battle, stageItem, menu;
    Ghost ghost, target;
    int32_t stage, pending;
    int slot, action;
} View;
static Ptr image;
static HANDLE logFile = INVALID_HANDLE_VALUE;
#ifdef SG_PORTABLE
#include "release/log.h"
#else
static char offlineText[32769];

static void event(const char *what, int current, int pending) {
    if (logFile==INVALID_HANDLE_VALUE) return;
    char msg[196];
    DWORD written;
    int size=snprintf(msg,sizeof msg,"{\"ms\":%llu,\"event\":\"%s\",\"current\":%d,\"pending\":%d}\n",
        (unsigned long long)GetTickCount64(),what,current,pending);
    if (size>0 && size<(int)sizeof msg) WriteFile(logFile,msg,size,&written,NULL);
}
#endif
static int localRead(Ptr p,void *dst,size_t n) {
    SIZE_T actual=0;
    return p>=0x10000 && p<0x7fffffff0000ULL && n<=256 &&
        ReadProcessMemory(GetCurrentProcess(),(void*)p,dst,n,&actual) && actual==n;
}
#define GET(p,x) localRead((p),&(x),sizeof(x))
static int ptr(Ptr p,Ptr *out) {
    return GET(p,*out) && *out>=65536 && *out<0x7fffffff0000ULL && (*out%8)==0;
}
static int same(Ghost a,Ghost b) { return a.type==b.type && a.index==b.index; }
static int plausible(Ghost g) {
    return g.type>=0 && g.type<=2 && g.index>=0 && g.index<(g.type?64:1280);
}
static Ptr battle(Ptr sys) {
    Ptr count,head,table,mask,chain[2],node,info,settings;
    uint32_t key,k;
    if (!GET(sys+0x58,count) || !count || count>512 ||
        !GET(sys+0x88,key) || !GET(sys+0x78,mask) || mask>65535 || (mask&(mask+1)) ||
        !ptr(sys+0x60,&table) || !ptr(sys+0x50,&head) ||
        !GET(table+16*(key&mask),chain)) return 0;
    node=chain[1];
    for (unsigned i=0;i<16 && i<count && node!=head;i++) {
        if (!GET(node+16,k)) break;
        if (key==k) {
            if (ptr(node+24,&info) && ptr(info+8,&settings)) return settings;
            break;
        }
        if (node==chain[0] || !ptr(node+8,&node)) break;
    }
    return 0;
}
static int view(View *v,int needGhost) {
    Ptr root,first,last,actor=0,item=0,fallback=0,target;
    if (!ptr(image+SG_OWNER,&v->owner) || !(v->battle=battle(v->owner)) ||
        !GET(v->battle+0x198,v->stage) || !ptr(image+SG_SELECTION,&root) ||
        !ptr(root,&first) || !ptr(root+8,&last) || last<=first || last-first>256) return 0;
    for (Ptr it=first;it<last;it+=8) {
        Ptr entry;
        int type;
        if (!ptr(it,&entry) || !GET(entry+8,type)) return 0;
        if (type==1) { if (item) return 0; item=entry; }
        if (type==0) { if (actor) return 0; actor=entry; }
        if (type==2) fallback=entry;
    }
    if (!item || !GET(item+0x14,v->pending)) return 0;
    v->stageItem=item;
    if (!needGhost) return 1;
    if (!actor) actor=fallback;
    int8_t slot;
    if (!actor || !GET(actor+0x18,slot) || slot<0 || slot>=3) return 0;
    v->slot=slot;
    Ptr record=v->battle+0x30+0x84*slot;
    unsigned char flags[3];
    return GET(record,flags) && flags[0] && flags[2] && GET(record+0x4c,v->ghost) &&
        plausible(v->ghost) && ptr(v->owner+0x28,&target) && GET(target+0x1e0,v->target);
}
#ifndef SG_PORTABLE
static int offline(void) {
#ifndef SG_TEST
    DWORD pid=0, pidSize=sizeof pid;
    if(RegGetValueW(HKEY_CURRENT_USER,L"Software\\Valve\\Steam\\ActiveProcess",L"pid",
        RRF_RT_REG_DWORD,NULL,&pid,&pidSize)!=ERROR_SUCCESS || !pid || pid!=SG_STEAM_PID) return 0;
#endif
    HANDLE h=CreateFileW(STEAM_LOG,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                         NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(h==INVALID_HANDLE_VALUE) return 0;
    LARGE_INTEGER size,offset;
    DWORD n=0;
    if(GetFileSizeEx(h,&size)) {
        offset.QuadPart=size.QuadPart>32768 ? size.QuadPart-32768 : 0;
        if(SetFilePointerEx(h,offset,NULL,FILE_BEGIN) && !ReadFile(h,offlineText,32768,&n,NULL)) n=0;
    }
    CloseHandle(h);
    offlineText[n]=0;
    int ok=0;
    char *line=offlineText;
    while(line && *line) {
        char *next=strchr(line,'\n');
        if(next) *next++=0;
        if(strstr(line,"Client version:") || strstr(line,"Log session ended")) ok=0;
        if(strstr(line,"[Logged Off,") && (strstr(line,"user initiated logoff") || strstr(line,"LogOff()"))) ok=1;
        if(strstr(line,"[Logged On,") || strstr(line,"[Logging On,") || strstr(line,"[Connecting,") ||
           strstr(line,"[Connected,") || strstr(line,"LogOnResponse") || strstr(line,"Connect()")) ok=0;
        line=next;
    }
    SecureZeroMemory(offlineText,sizeof offlineText);
    return ok;
}
#endif
#ifndef SG_TEST
static int buildOK(void) {
    WCHAR path[1024];
    DWORD count=GetModuleFileNameW(NULL,path,1024);
    if (!count || count>=1024) return 0;
#ifdef SG_PORTABLE
    const WCHAR *name=wcsrchr(path,L'\\');
    if (!name || _wcsicmp(name+1,L"Polaris-Win64-Shipping.exe")) return 0;
#else
    if (_wcsicmp(path,GAME_FILE)) return 0;
#endif
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,
                             OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,NULL);
    if(file==INVALID_HANDLE_VALUE) return 0;
    BCRYPT_ALG_HANDLE alg=NULL;
    BCRYPT_HASH_HANDLE hash=NULL;
    static BYTE block[131072];
    BYTE digest[32],expected[32]=GAME_SHA_BYTES;
    int ok=0;
    if (BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,NULL,0)>=0 &&
        BCryptCreateHash(alg,&hash,NULL,0,NULL,0,0)>=0) {
        DWORD n;
        while(ReadFile(file,block,sizeof block,&n,NULL)) {
            if(!n) {
                ok=BCryptFinishHash(hash,digest,sizeof digest,0)>=0 &&
                    !memcmp(digest,expected,sizeof digest);
                break;
            }
            if(BCryptHashData(hash,block,n,0)<0) break;
        }
    }
    if(hash) BCryptDestroyHash(hash);
    if(alg) BCryptCloseAlgorithmProvider(alg,0);
    CloseHandle(file);
    return ok;
}
#endif
