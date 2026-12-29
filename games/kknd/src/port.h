#pragma once
#include <stdio.h>
#include <SDL3/SDL.h>
#include "dos32.h"

void fail(const char *format, ...);
void timer_poll(void);
void start_audio(bool replay);
void end_audio(FILE *trace);
void mix_frame(void);
SDL_IOStream *game_file(const char *name, const char *mode);
int service(int n, dos32_regs *r);
void sos(uint32_t pc);
SDL_IOStream *disc_file(const char *name);
void close_files(void);
