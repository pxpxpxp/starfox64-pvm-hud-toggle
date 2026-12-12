#include "m64p_plugin.h"
extern unsigned keys;
m64p_error PluginGetVersion(m64p_plugin_type *p,int*v,int*a,const char**n,int*c){
 if(p)*p=M64PLUGIN_INPUT;if(v)*v=0x10000;if(a)*a=0x020100;if(n)*n="Script";if(c)*c=0;return M64ERR_SUCCESS;
}
void InitiateControllers(CONTROL_INFO ci){ for(int i=0;i<4;i++) ci.Controls[i]=(CONTROL){i==0,0,PLUGIN_NONE,CONT_TYPE_STANDARD}; }
void GetKeys(int i,BUTTONS*b){b->Value=i?0:keys;}
int RomOpen(void){return 1;}
void RomClosed(void){}
void SDL_KeyDown(int a,int b){}
void SDL_KeyUp(int a,int b){}
void ReadController(int i,unsigned char*b){}
void ControllerCommand(int i,unsigned char*b){}
