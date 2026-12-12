#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "plugin/mupen64plus/gfx_m64p.h"
#include "output/vdac.h"
int32_t win_width,win_height,win_fullscreen;
extern void step(int, uint8_t*,uint32_t**,struct n64video_frame_buffer*);
static int count;
static struct n64video_frame_buffer buf;
void vdac_init(struct n64video_config* cfg) {fprintf(stderr,"RDRAM=%u\n",cfg->gfx.rdram_size);}
void vdac_write(struct n64video_frame_buffer* f){ buf=*f; }
void vdac_read(struct n64video_frame_buffer* f,bool a){ f->width=buf.width; f->height=buf.height; }
void vdac_sync(bool valid){step(++count,gfx.RDRAM,(uint32_t**)&gfx.VI_STATUS_REG,valid?&buf:NULL);}
void vdac_close(void){}
void screen_toggle_fullscreen(void){}
