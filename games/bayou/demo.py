"""Bayou Crossing. Original AGI v2 resources with a two-cel pirogue."""
from itertools import groupby
from math import isqrt
from random import Random
from struct import pack


def picture():
    rng = Random(1979)
    pic = bytearray()

    def line(color, *xy):
        pic.extend((0xf0, color, 0xf6, *xy))

    def box(c, x, y, w, h):
        for j in range(y, y+h):
            line(c, x, j, x+w-1, j)

    # A banded sunset with a broken reflection in the channel.
    for c, y, h in [(1, 0, 25), (5, 25, 23), (12, 48, 21), (14, 69, 13),
                    (3, 82, 26), (1, 108, 60)]:
        box(c, 0, y, 160, h)
    for _ in range(28):
        x, y = rng.randrange(159), rng.randrange(23)
        line(15, x, y, x, y)
    for i in range(-17,18):
        r = isqrt(289-i*i)
        line(14 if i>5 else 15, 88-r, 57+i, 88+r, 57+i)
    for i in range(27):
        x,y = rng.randrange(135),rng.randrange(28,74)
        line(5 if y>48 else 13,x,y,x+rng.randrange(3,24),y)
    for x in range(160):
        line(0,x,81,x,76-rng.randrange(8))
    for _ in range(235):
        x,y=rng.randrange(151),rng.randrange(83,168)
        line(3 if y>108 else 11,x,y,x+rng.randrange(2,9),y)
    for y in range(83,150,2):
        w=3+(150-y)//5
        x=88+rng.randrange(-7,8)
        line(14 if y<110 else 12,x-w,y,x+w,y)

    def cypress(x,top,foot,r):
        box(0,x-1,top,3,foot-top)
        for side in [-1,1]:
            line(0,x,foot-14,x+side*2,foot-5,x+side*5,foot)
            line(0,x,top+32,x+side*6,top+9)
        for y in range(top,top+23):
            half=min(r,3+(y-top)*2)
            line(0,x-half+rng.randrange(3),y,x+half-rng.randrange(3),y)
        for j in range(x-r,x+r,2):
            line(0,j,top+16,j,top+rng.randrange(22,39))
    cypress(38,31,89,12)
    cypress(12,4,107,12)
    cypress(146,13,89,13)
    # Stilt cabin, lamp and landing.
    for x in range(117,152,8):
        box(0,x,83,2,17)
    box(6,116,61,29,25)
    for y in range(60,86,4):
        line(4,116,y,144,y)
    for j in range(15):
        line(0,129-j,47+j,131+j,47+j)
    box(0,130,69,8,17)
    box(14,119,67,7,9)
    line(6,122,67,122,75)
    line(6,119,71,125,71)
    box(0,112,86,46,4)
    for y in range(91,125,5):
        box(6,133,y,27,4)
    box(0,134,103,2,32)
    box(0,132,100,6,9)
    box(14,133,101,4,6)
    for x in list(range(0,50,2))+list(range(115,160,2)):
        y=rng.randrange(144,166)
        line(2,x,167,x,y)
        line(0,x,167,min(159,x+3),y+1)
    pic.append(0xff)
    return bytes(pic)


def view():
    def cel(tilt):
        rows=['.....EEE.......','....EEEEE......','.....66........',
              '.....CC..F.....','.....CCCFF.....','.....CC.F......',
              'F....CC.F.....F','.EEEEEEEEEEEEE.','..66666666666..',
              '...444444444...','........F......','.......FFF.....']
        b=bytearray([15,len(rows),0])
        for y,row in enumerate(rows):
            if tilt and y>8:
                row=row.replace('F','.')
                row=row[:11]+'F'+row[12:]
            for color,run in groupby(row):
                b.append((int(color,16) if color!='.' else 0)*16+len(list(run)))
            b.append(0)
        return b
    a,b=cel(False),cel(True)
    loop=pack('<BHH',2,5,5+len(a))+a+b
    return pack('<HBHH',1,1,7+len(loop),7)+loop+b'Pirogue\0'


def crypt(data):
    return bytes(c ^ b'Avis Durgan'[i%11] for i,c in enumerate(data))


def logic():
    def when(test,body):
        return bytes([255,*test,255])+pack('<H',len(body))+bytes(body)
    # Logic 0 starts in room 1. All game rules run in the interpreter.
    code=when([1,0,0],[18,1])
    code+=when([7,5],[
        111,2,24,1, 3,10,1, 63,94, 3,30,0, 24,30,25,30,26,
        30,0,33,0,41,0,0,37,0,12,123,35,0,
        109,14,0,103,0,2,1,109,15,0,103,23,1,2,120])
    # said() recognizes a dictionary group. Responses occupy the row under the title.
    for group,msg in [(2,3),(3,5)]:
        code+=when([14,1,group,0],[105,1,1,0,109,11,0,103,1,1,msg])
    code+=when([14,1,4,0],[134,1])
    code+=when([14,1,5,0],[3,3,0,37,0,12,123,3,6,0,132,109,15,0,103,23,1,2])
    code+=when([1,3,0,11,0,114,111,133,135],
               [77,0,3,3,1,109,10,0,103,23,1,4])
    code+=b'\0'
    messages=['B A Y O U   C R O S S I N G      Q9',
              'Paddle to the dock. HELP / LOOK / QUIT',
              'Arrows steer. Repeat to stop. ^Q quits',
              'Mail delivered! Type AGAIN to replay. ',
              'A lantern glows by the cypress cabin.']
    text=bytearray()
    offsets=bytearray()
    for msg in messages:
        offsets+=pack('<H',2+2*len(messages)+len(text))
        text+=msg.encode()+b'\0'
    return pack('<H',len(code))+code+pack('<BH',len(messages),2+len(offsets)+len(text))+offsets+crypt(text)


def words():
    table=bytearray(52)
    for word,group in [('again',5),('help',2),('look',3),('quit',4)]:
        i=(ord(word[0])-97)*2
        table[i:i+2]=pack('>H',len(table))
        table.append(0)
        table.extend(ord(c)^127 for c in word)
        table[-1]|=128
        table.extend(pack('>H',group))
    return table


def resources():
    data={'words.tok':words(),'object':crypt(bytes([0,0,1])),'snddir':b''}
    vol=bytearray()
    for name,res in [('logdir',logic()),('picdir',picture()),('viewdir',view())]:
        data[name]=len(vol).to_bytes(3,'big')
        vol+=b'\x12\x34\0'+pack('<H',len(res))+res
    data['vol.0']=vol
    return data
