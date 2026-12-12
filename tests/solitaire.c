/* Test the actual selected rules with drawing and delay calls disabled.
 * Run after build.py --solitaire. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define game_FColor(...)
#define game_BColor(...)
#define game_Font(...)
#define game_CurXY(...)
#define game_puts(...)
#define game_write(...)
#define game_ErLine(...)
#define game_ErEOLine(...)
#define game_Clear(...)
#define game_PSet(...)
#define LSet(...)
#define RPoint(...)
#define Circle(...)
#define SetDPtr(...)
#define Box(...)
#define Bar(...)
#define DfnGPBuf(...)
#define GetBlk(...)
#define PutBlk(...)
#define KilBuf(...)
#define tsleep(...)
#define cwait(...)
#define CGfxCircle(...)
static int failed, quit_requested;
static int cards_ready(void) { return 1; }
static int next_card(void) { static int index; return index++ % 52; }
static void refresh(int,int);
static void de_sel(void);
#include "solitaire.inc"

static void choose(int i, int j)
{
    int action;
    check_loc(xpos[i][j]+10,ypos[i][j]+5,&action,&row,&col);
    assert(action==3 && row==i && col==j);
    s_pyr();
}

int main(void)
{
    new_display();
    assert(dptr == 28 && !pptr);
    choose(0,0);
    assert(!selcnt && pyr[0][0].card==0);
    pyr[6][0].card=0;
    pyr[6][1].card=11;
    choose(6,0);
    choose(6,1);
    assert(!selcnt && pyr[6][0].card==-1 && pyr[6][1].card==-1);
    pyr[5][0].card=12;
    choose(5,0);
    assert(pyr[5][0].card==-1);
    pyr[6][2].card=2;
    pyr[6][3].card=3;
    choose(6,2);
    choose(6,3);
    assert(!selcnt && pyr[6][2].card==2 && pyr[6][3].card==3);
    choose(6,2);
    de_sel();
    assert(!pisel && !pysel && !selcnt);
    deal_deck();
    assert(pptr==3 && dptr==31);
    pile[2].card=9;
    s_pile();
    choose(6,2);
    assert(pptr==2 && pyr[6][2].card==-1);
    for (int i=0;i<7;++i) deal_deck();
    assert(dptr==52 && pptr==23);
    deal_deck();
    assert(pptr==3 && dptr==32);
    pptr=0;
    dptr=52;
    some_used=1;
    deal_deck();
    assert(!pptr && dptr==52);
    new_display();
    assert(!pisel && !pysel && !selcnt);
    for (int i=6;i>=0;--i)
        for (int j=0;j<=i;++j) {
            pyr[i][j].card=12;
            choose(i,j);
        }
    assert(won_game);
    puts("PASS Pyramid rules, selections, deal, recycle, empty pile and win");
}
