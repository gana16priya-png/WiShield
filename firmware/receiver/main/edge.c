#include "edge.h"
#include "model.h"
#include <string.h>
#include <math.h>

int ws_version(void) { return WS_MODEL_VERSION; }

bool ws_valid(const ws_profile *p)
{
    if (!p || !p->version || !p->link || !p->channel || p->channel > 11) return false;
    unsigned good = 0;
    for (int i=0; i<4; ++i) {
        if (!(p->center[i]>=0 && p->center[i]<=181 && p->noise[i]>=0 && p->noise[i]<=181 &&
              p->weight[i]>=0 && p->weight[i]<=1)) return false;
        good += p->weight[i]>0;
    }
    return good>=3;
}

static float adjust(float v, const ws_profile *p, int i)
{
    return 64+(v-p->center[i])*2*p->weight[i]/fmaxf(1,p->noise[i]);
}

bool ws_prepare(const int8_t *qi, size_t bytes, const ws_profile *p, float out[4])
{
    if (!qi || !out || bytes!=8 || (p && !ws_valid(p))) return false;
    for (int j=0;j<4;j++) {
        int a=qi[2*j], b=qi[2*j+1];
        if (a<=-128 || b<=-128 || a>=127 || b>=127) return false;
        float v=sqrtf((float)(a*a+b*b));
        out[j]=p ? adjust(v,p,j) : v;
    }
    return true;
}

static int8_t quant(float v)
{
    return (int8_t)lrintf(fminf(127,fmaxf(-127,v)));
}

bool ws_predict(const float *x, size_t n, float scores[8])
{
    if (!x || !scores || n!=256) return false;
    int8_t input[256], pool[32]={0};
    for (int i=0;i<256;i++) {
        if (!isfinite(x[i]) || fabsf(x[i])>512) return false;
        input[i]=quant((x[i]-64)/(16*WS_SX));
    }
    for (int j=0;j<8;j++) {
        for (int t=0;t<30;t++) {
            int32_t a=ws_bias[j];
            for (int i=0;i<20;i++) a+=input[t*8+i]*ws_kernels[j*20+i];
            int k=j*4+(t>=7)+(t>=15)+(t>=22);
            int8_t v=quant(a*WS_POOL_GAIN);
            if (v>pool[k]) pool[k]=v;
        }
    }
    float top=-INFINITY, sum=0;
    for (int j=0;j<8;j++) {
        int32_t a=ws_offsets[j];
        for (int i=0;i<32;i++) a+=pool[i]*ws_head[j*32+i];
        scores[j]=a*WS_LOGIT_GAIN;
        top=fmaxf(top,scores[j]);
    }
    for (int i=0;i<8;i++) sum+=(scores[i]=expf(scores[i]-top));
    for (int i=0;i<8;i++) scores[i]/=sum;
    return true;
}

static int fault(ws_edge *s)
{
    s->filled=s->next=s->hop=s->streak=s->quiet=0;
    s->trigger=0;
    s->faults++;
    return WS_FAULT;
}

int ws_push(ws_edge *s, const float row[4], uint64_t seq, uint64_t time,
            const ws_profile *profile, ws_result *out)
{
    if (!s || !out) return WS_FAULT;
    if (!row || (profile && !ws_valid(profile)) ||
        (s->filled && (seq!=s->seq+1 || time<=s->time ||
         time-s->time<16000 || time-s->time>24000))) return fault(s);
    for (int j=0;j<4;j++) if (!(row[j]>=0 && row[j]<=181)) return fault(s);
    s->seq=seq;
    s->time=time;
    memcpy(s->rows[s->next],row,4*sizeof(float));
    s->next=(s->next+1)%64;
    if (s->filled<64) {
        if (++s->filled<64) return WS_FILL;
    } else if (++s->hop<16) return WS_FILL;
    s->hop=0;
    *out=(ws_result){.time=time,.seq=seq};
    float x[256], trace[64]={0}, scores[8], tail=0, noise=0;
    for (int i=0;i<64;i++) {
        for (int j=0;j<4;j++) {
            x[i*4+j]=s->rows[(s->next+i)%64][j];
            trace[i]+=x[i*4+j]*0.25f;
        }
        out->mean+=trace[i]/64;
        if (i>=48) tail+=trace[i]/16;
        if (i>=8) out->rapid=fmaxf(out->rapid,fabsf(trace[i]-trace[i-8]));
    }
    for (int i=0;i<64;i++) {
        float d=trace[i]-out->mean;
        out->variance+=d*d/64;
        if (i>=48) noise+=(trace[i]-tail)*(trace[i]-tail)/16;
    }
    if (out->variance<1e-6f || !ws_predict(x,256,scores)) return fault(s);
    for (int j=0;j<8;j++) if (scores[j]>out->confidence) {
        out->label=j;
        out->confidence=scores[j];
    }
    if (out->confidence<0.55f) out->label=7;
    out->fall=scores[5];
    if (profile) {
        for (int i=0;i<256;i++) {
            float v=adjust(x[i],profile,i%4);
            x[i]=i<4 ? v : 0.75f*v+0.25f*x[i-4];
        }
        if (!ws_predict(x,256,scores)) return fault(s);
        out->fall=fmaxf(out->fall,scores[5]);
    }
    if (s->trigger && time-s->trigger>4000000) s->trigger=s->quiet=s->streak=0;
    bool strong=out->fall>=0.55f && out->rapid>=22 && time>=s->until;
    s->streak=strong?s->streak+1:0;
    if (strong && !s->trigger) s->trigger=time;
    s->quiet=s->trigger && time>s->trigger && noise<=9 ? s->quiet+1 : 0;
    out->state=s->trigger ? WS_PENDING : WS_NORMAL;
    if (s->quiet>=3 || s->streak>=4) {
        out->state=WS_EVENT;
        s->trigger=s->quiet=s->streak=0;
        s->until=time+15000000;
    }
    return out->state;
}

bool ws_enqueue(ws_outbox *q, ws_result item)
{
    if (q->count>=WS_CAPACITY) { q->overflow++; return false; }
    q->items[(q->start+q->count++)%WS_CAPACITY]=item;
    return true;
}

bool ws_ack(ws_outbox *q, uint64_t seq)
{
    if (!q->count || q->items[q->start].seq!=seq) return false;
    q->start=(q->start+1)%WS_CAPACITY;
    q->count--;
    return true;
}
