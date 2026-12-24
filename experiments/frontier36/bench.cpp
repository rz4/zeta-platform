#include "Vbench.h"
#include <cstdio>
#include <cstdlib>
#include <array>
#include <iostream>
#include <string>
#include <algorithm>
using namespace std;
Vbench *d;
unsigned cycles=0,mem[32768],farval[1<<24];
#define CHECK(x) do { if(!(x)){fprintf(stderr,"FAIL at %d cycle %u: %s\n",__LINE__,cycles,#x);exit(1);} }while(0)
void tick(){d->clk=1;d->eval();d->clk=0;d->eval();++cycles;CHECK(!d->violation && cycles<60000000);}
void prog(unsigned p,unsigned v){
 mem[p]=v; d->prog_we=1;d->prog_addr=p;d->prog_wdata=v;tick();d->prog_we=0;d->eval();
 int flush=0;while(d->prog_busy){flush+=d->ic_flush;tick();} if(d->ready)CHECK(flush==1);
}
unsigned fetch(unsigned l){
 unsigned t=cycles,j=0;
 d->ic_req=1;d->ic_line=l;
 do{tick();if(d->ic_we){CHECK(d->ic_wo==j);CHECK(d->ic_wd==mem[8*l+j]);j++;}}while(!d->ic_done);
 CHECK(j==8);tick();d->ic_req=0;return cycles-t;
}
void farop(unsigned a,unsigned n,unsigned value=0){
 d->req=1;d->wr=n==0;d->addr=a;d->wdata=value;d->rlen=n;
 tick();d->req=0;
 if(!n)farval[a]=value;
 unsigned j=0;
 do{tick();if(d->ack){if(n)CHECK(d->rdata==farval[(a+j)&0xffffff]);j++;}}while(j<max(1u,n));
}
int main(int argc,char**argv){
 Verilated::commandArgs(argc,argv);d=new Vbench;d->clk=0;d->eval();
 tick();tick();d->rst_n=1;
 for(unsigned a=0;a<32768;a++)prog(a,(a*0x91234567u)^0x55aa3322u);
 d->core_en=1;unsigned t=cycles;
 while(!d->ready)tick();
 cerr<<"migration "<<cycles-t<<" clocks\n";
 for(int i=0;i<4096;i++)fetch(i);
 for(unsigned a=0xff8000;a<0x1000000;a+=4096)farop(a,4096);
 for(unsigned a:{0u,511u,512u,0xff7ffeu,0xff7fffu,0xff8000u,0xff8001u,0xff8007u,0xffffffu})
  farop(a,0,a^0xa5a53c3c);
 farop(0xff7ffe,4096);farop(0xfffff8,8);farop(0,513);
 d->g_req=1;while(!d->g_gnt)tick();
 d->req=1;d->addr=0xff8000;d->rlen=1;tick();d->req=0;
 for(int i=0;i<35;i++){tick();CHECK(!d->ack);}
 d->g_req=0;while(!d->ack)tick();CHECK(d->rdata==farval[0xff8000]);
 for(unsigned a:{0u,1u,7u,8u,1023u,1024u,32767u}){prog(a,~mem[a]);fetch(a/8);}
 farop(0xff7ffe,4096);
 for(int i=0;i<4096;i++)fetch(i);
 cerr<<"PASS all program words, FAR zero sweep, alias, boundary, guest stall, overlays, SDRAM protocol\n";
 int tag[128],old[256];fill_n(tag,128,-1);fill_n(old,256,-1);
 unsigned nf=0,pc,count,m4,m8,wait,tot=0; string token;
 cout<<"frame,instructions,miss4,miss8,base_wait,rtl_wait,saved\n";
 while(cin>>count){
 m4=m8=wait=0;
 for(unsigned i=0;i<count;i++){
 CHECK(bool(cin>>pc));CHECK(pc<32768);int a=pc/4,b=pc/8;
 if(old[a%256]!=a){old[a%256]=a;m4++;}
 if(tag[b%128]!=b){tag[b%128]=b;m8++;wait+=fetch(b);}
 tick();
 }
 cout<<21900+nf<<","<<count<<","<<m4<<","<<m8<<","<<34*m4<<","<<wait<<","<<int(34*m4)-int(wait)<<"\n";nf++;tot+=count;
 }
 CHECK(nf==10 && tot==382629);delete d;
}
