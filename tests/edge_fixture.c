#include "edge.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

int main(void)
{
    ws_edge ring={0};
    ws_result result={0};
    ws_outbox q={0};
    float row[4]={64,64,64,64}, scores[8], input[256]={0};
    ws_profile p={1,1,6,{64,63,62,61},{2,2,1,1},{1,1,.5f,.5f}};
    assert(ws_version()==901 && ws_valid(&p));
    p.weight[1]=NAN;
    assert(!ws_valid(&p));
    assert(!ws_predict(input,255,scores));
    input[2]=NAN;
    assert(!ws_predict(input,256,scores));
    assert(ws_push(&ring,row,0,0,NULL,&result)==WS_FILL);
    assert(ws_push(&ring,row,2,40000,NULL,&result)==WS_FAULT);
    assert(ws_push(&ring,row,3,60000,NULL,&result)==WS_FILL);
    assert(ws_push(&ring,row,4,90000,NULL,&result)==WS_FAULT);
    for (unsigned i=0;i<WS_CAPACITY;i++) {
        result.seq=i;
        assert(ws_enqueue(&q,result));
    }
    assert(!ws_enqueue(&q,result) && q.overflow==1);
    assert(!ws_ack(&q,1));
    for (unsigned i=0;i<WS_CAPACITY;i++) assert(ws_ack(&q,i));
    assert(!q.count);
    unsigned events=0, windows=0;
    for (int i=0;i<256;i++) {
        assert(scanf("%f%f%f%f",&row[0],&row[1],&row[2],&row[3])==4);
        int state=ws_push(&ring,row,i,i*20000,NULL,&result);
        if (state>0) windows++;
        if (state==WS_EVENT) events++;
    }
    printf("events=%u windows=%u ring=%zu result=%zu outbox=%zu\n",
           events,windows,sizeof(ring),sizeof(result),sizeof(q));
    assert(windows==13 && events==1);
    return 0;
}
