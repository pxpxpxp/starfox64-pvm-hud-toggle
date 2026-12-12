#define M64P_CORE_PROTOTYPES
#include "m64p_frontend.h"
#include "m64p_common.h"
#include "m64p_config.h"
#include "core/n64video.h"
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
unsigned keys;
static int last, early;
static FILE *logfile;
static unsigned sy[9];
#define W(i) (*(unsigned*)(ram+(i)))
#define B(i) (ram[(i)^3])
static int capture(int f) {
 if(early)return f==481 || f==701 || (f>=5588 && f<=5611) || (f>=5678 && f<=5683);
 return f==60 || f==480 || f==700 || f==980 || f==1200 || (f>=1400 && f%200==0) ||
 (f>=4400 && f%40==0) || (f>=5850 && f<=6300 && f%10==0) || f==5954||f==5990||f==6255||f==6416||f==6950 ||
 (f>=5916&&f<=5924) || (f>=5986&&f<=5994) || (f>=6412&&f<=6420);
}
void step(int f,uint8_t*ram,uint32_t**vi,struct n64video_frame_buffer*fb){
 if(f==1){int speed=0;CoreDoCommand(M64CMD_CORE_STATE_SET,M64CORE_SPEED_LIMITER,&speed);}
 unsigned p=W(sy[6])&0xffffff;
 if(!p||p>=0x7ff000)p=0;
 keys=0;
 if(f>=500 && f<3200 && f%36<6 && W(sy[0])!=7) keys=(f<760 || (f>=864 && f%72<6))?0x10:0x80;
 if(early && sy[7] && f>=5440 && f<5452)keys=0x22;
 if(sy[7] && ((f>=5960&&f<5972)||(f>=6200&&f<6212)))keys=0x22;
 if((f>=6340&&f<6350)||(f>=6500&&f<6510))keys=0x10;
 fprintf(logfile,"%d,%u,%u,%u,%u,%u,%u,%u,%u,%08x,%08x,%08x,%u,%u,%d,%d",f,W(sy[0]),W(sy[1]),W(sy[2]),W(sy[3]),B(sy[4]),W(sy[5]),sy[7]?B(sy[7]):0,p?W(p+0x1c8):0,p?W(p+0x74):0,p?W(p+0x78):0,p?W(p+0x7c):0,sy[8]?W(sy[8]):0,keys,fb?fb->width:0,fb?fb->height:0);
 for(int i=0;i<14;i++)fprintf(logfile,",%x",*vi[i]);
 fputc('\n',logfile);
 if(f%200==0){fprintf(stderr,"VI %d state=%u play=%u game=%u player=%u\n",f,W(sy[0]),W(sy[1]),W(sy[2]),p?W(p+0x1c8):0);fflush(logfile);}
 if(fb && capture(f)){
  char name[128];sprintf(name,"%05d.rgba",f);FILE*out=fopen(name,"wb");
  for(unsigned y=0;y<fb->height;y++)fwrite(fb->pixels+y*fb->pitch,4,fb->width,out);
  fclose(out);
 }
 if(f>=last) CoreDoCommand(M64CMD_STOP,0,NULL);
}
void debug(void*c,int l,const char*m){if(l<=2)fprintf(stderr,"%d %s\n",l,m);}
#define CHECK(x) do{int e=(x); if(e){fprintf(stderr,"%s failed (%d)\n",#x,e);exit(1);}}while(0)
int main(int argc,char**argv){
 if(argc!=14)return 2;
 FILE*rom=fopen(argv[1],"rb");if(!rom)return 3; fseek(rom,0,SEEK_END);int sz=ftell(rom);rewind(rom);
 void*data=malloc(sz);if(fread(data,1,sz,rom)!=sz)return 4;fclose(rom);
 early=getenv("EARLY_GAUGES")!=NULL;
 last=atoi(argv[2]); for(int i=0;i<9;i++)sy[i]=strtoul(argv[5+i],NULL,16)&0x7fffff;
 void*core=dlopen("libmupen64plus.so.2",RTLD_NOW);
 CHECK(CoreStartup(0x020001,argv[3],argv[4],NULL,debug,NULL,NULL));
 CHECK(CoreDoCommand(M64CMD_ROM_OPEN,sz,data));free(data);
 char*paths[]={"./video.so","./input.so","./rsp/projects/unix/mupen64plus-rsp-cxd4-sse2.so"};
 int types[]={M64PLUGIN_GFX,M64PLUGIN_INPUT,M64PLUGIN_RSP};
 void*handles[3];
 for(int i=0;i<3;i++){handles[i]=dlopen(paths[i],RTLD_NOW|RTLD_LOCAL);if(!handles[i]){fprintf(stderr,"%s\n",dlerror());return 5;}
 ptr_PluginStartup init=dlsym(handles[i],"PluginStartup"); if(init)CHECK(init(core,NULL,debug));
 CHECK(CoreAttachPlugin(types[i],handles[i]));}
 m64p_handle h;CHECK(ConfigOpenSection("Video-AngrylionPlus",&h));
 int n=2;CHECK(ConfigSetParameter(h,"NumWorkers",M64TYPE_INT,&n)); int off=0; CHECK(ConfigSetParameter(h,"ViHideOverscan",M64TYPE_BOOL,&off));
 if(chdir(argv[3]))return 6;
 logfile=fopen("trace.csv","w");
 fprintf(logfile,"vi,state,play,game,sys,rate,level,hud,player,x,y,z,cs,keys,w,h,status,origin,width,intr,parity,timing,vsync,hsync,leap,hstart,vstart,burst,xscale,yscale\n");
 CHECK(CoreDoCommand(M64CMD_EXECUTE,0,NULL));
 fclose(logfile);
 for(int i=2;i>=0;i--){CoreDetachPlugin(types[i]);ptr_PluginShutdown end=dlsym(handles[i],"PluginShutdown");if(end)end();}
 CoreDoCommand(M64CMD_ROM_CLOSE,0,NULL); CoreShutdown();
}
