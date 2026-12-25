#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define W 1920
#define H 1080
#define N 14000
typedef struct{float x,y,r,vx,vy,st,p1,p2,tr,hold,wob;int on,hero;}D;
static D d[N];static unsigned char cl[W*H*3],le[W*H*3],fo[W*H*3],out[W*H*3];
static float Hh[W*H],A[W*H],F[W*H],G[W*H];
static unsigned s=12345;static float U(){s^=s<<13;s^=s>>17;s^=s<<5;return (s&0xffffff)/16777216.f;}
static float cla(float v,float a,float b){return v<a?a:v>b?b:v;}
static float ss(float a,float b,float x){x=cla((x-a)/(b-a),0,1);return x*x*(3-2*x);}
static int hi=0;
static int add(float x,float y,float r){for(int k=0;k<N;k++){int i=(hi+k)%N;if(!d[i].on){hi=i+1;d[i]=(D){x,y,r,0,0,0,U()*6.28f,U()*6.28f,y,0,U()*6.28f,1,0};return i;}}return -1;}
#define CS 40
static int head[(W/CS+3)*(H/CS+8)],nx[N];
static int cell(float x,float y){int a=cla(x/CS+1,0,W/CS+2),b=cla(y/CS+3,0,H/CS+7);return b*(W/CS+3)+a;}
static void step(){
  /* lluvia fina que se posa */
  for(int k=0;k<9;k++)add(U()*W,U()*H,1.6f+2.6f*powf(U(),3));
  if(U()<.55f)add(U()*W,U()*H,5+9*powf(U(),2));
  if(U()<.05f)add(U()*W,U()*H*.5f,15+6*U());
  memset(head,-1,sizeof head);
  for(int i=0;i<N;i++)if(d[i].on){int c=cell(d[i].x,d[i].y);nx[i]=head[c];head[c]=i;}
  for(int i=0;i<N;i++){D*a=&d[i];if(!a->on||a->r<4)continue;
    float rc=17;
    if(a->hold>0)a->hold-=1;
    float tv=0;if(a->r>rc&&a->hold<=0){a->wob+=.05f;tv=cla((a->r-rc)*.62f+1.1f,0,11)*(.72f+.5f*sinf(a->wob*1.7f+a->p1)*sinf(a->wob*.6f+a->p2));if(tv<.3f)tv=.3f;if(!a->hero&&U()<.008f)a->hold=15+U()*60;}
    a->vy+=(tv-a->vy)*(tv>a->vy?.07f:.16f);
    if(a->vy>.25f){
      float pull=0;int cx=a->x/CS+1,cy=(a->y)/CS+3;
      for(int yy=cy;yy<=cy+2;yy++)for(int xx=cx-1;xx<=cx+1;xx++){if(xx<0||yy<0||xx>W/CS+2||yy>H/CS+7)continue;
        for(int j=head[yy*(W/CS+3)+xx];j>=0;j=nx[j])if(j!=i&&d[j].on&&d[j].r>3&&d[j].y>a->y){float dx=d[j].x-a->x,dy=d[j].y-a->y;pull+=dx*d[j].r/(dx*dx+dy*dy+80);}}
      a->vx+=cla(pull*.10f,-.16f,.16f)+(U()-.5f)*.14f;a->vx*=.90f;
      a->x+=a->vx*cla(a->vy*.4f,0,1);a->y+=a->vy;
      a->r-=a->vy*(a->hero?.0022f:.0034f);
      if(a->y-a->tr>a->r*(1.5f+1.6f*U())){a->tr=a->y;float q=a->r*(.10f+.17f*U());add(a->x+(U()-.5f)*a->r*.5f,a->y-a->r*(1.5f+a->st),q<1.6f?1.6f:q);}
    }
    a->st+=(cla(a->vy*.16f,0,1.15f)-a->st)*.12f;
    /* fusiones */
    int cx=a->x/CS+1,cy=a->y/CS+3;
    for(int yy=cy-1;yy<=cy+1;yy++)for(int xx=cx-1;xx<=cx+1;xx++){if(xx<0||yy<0||xx>W/CS+2||yy>H/CS+7)continue;
      for(int j=head[yy*(W/CS+3)+xx];j>=0;j=nx[j])if(j!=i&&d[j].on&&!d[j].hero&&d[j].r<=a->r){float dx=d[j].x-a->x,dy=d[j].y-a->y,R=a->r*.93f+d[j].r*.6f;if(dx*dx+dy*dy<R*R){
        float k=a->r>rc?.55f:1.f;a->r=cbrtf(a->r*a->r*a->r+k*d[j].r*d[j].r*d[j].r);if(a->r>31)a->r=31;d[j].on=0;}}}
    if(a->y>H+90)a->on=0;
  }
}
static void smp(const unsigned char*b,float x,float y,float*o){x=cla(x,0,W-2);y=cla(y,0,H-2);int i=x,j=y;float u=x-i,v=y-j;const unsigned char*p=b+3*(j*W+i);for(int c=0;c<3;c++)o[c]=(p[c]*(1-u)+p[c+3]*u)*(1-v)+(p[c+3*W]*(1-u)+p[c+3*W+3]*u)*v;}
static void fogstep(){
  for(int i=0;i<W*H;i++)F[i]+=(1-F[i])*.0035f;
  for(int i=0;i<N;i++)if(d[i].on&&d[i].r>4){D*a=&d[i];float R=a->r*1.0f;int x0=a->x-R-2,x1=a->x+R+2,y0=a->y-R-2,y1=a->y+R*.4f;for(int y=y0<0?0:y0;y<=y1&&y<H;y++)for(int x=x0<0?0:x0;x<=x1&&x<W;x++){float q=1-ss(R*.50f,R*1.02f,hypotf(x-a->x,y-a->y));float v=1-q;if(v<F[y*W+x])F[y*W+x]=v;}}
}
static void render(){
  memset(Hh,0,sizeof Hh);memset(A,0,sizeof A);
  for(int i=0;i<N;i++)if(d[i].on){D*a=&d[i];float r=a->r,up=1+a->st*1.25f;int x0=a->x-r*1.25f-2,x1=a->x+r*1.25f+2,y0=a->y-r*up*1.25f-2,y1=a->y+r*1.25f+2;
    float am=r<4?.10f:.07f;if(a->st>.2f)am*=.5f;
    for(int y=y0<0?0:y0;y<=y1&&y<H;y++)for(int x=x0<0?0:x0;x<=x1&&x<W;x++){
      float dx=(x-a->x)/r,dy=(y-a->y)/r;if(dy<0){dy/=up;dx*=1+a->st*.55f*dy*dy;}else dy*=1.04f;
      float t2=dx*dx+dy*dy;if(t2>1.6f)continue;float th=atan2f(dy,dx);float sh=1+am*sinf(2*th+a->p1)+am*.6f*sinf(3*th+a->p2);
      float q=sqrtf(t2)/sh;float al=cla((1-q)*r+.5f,0,1);if(al<=0)continue;float qq=q>1?1:q;float h=r*.56f*(1-qq*qq);int k=y*W+x;
      float o=Hh[k];if(o>0){float m=r*.18f,z=m-fabsf(o-h);h=(o>h?o:h)+(z>0?z*z/(4*m):0);}Hh[k]=h;if(al>A[k])A[k]=al;}}
  #pragma omp parallel for
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int k=y*W+x;float f=cla(F[k]*(.93f+.07f*G[k]),0,1)*.70f;float c[3];for(int i=0;i<3;i++)c[i]=cl[3*k+i]*(1-f)+(fo[3*k+i]+(G[k]-.5f)*9)*f;
    float a=A[k];
    /* sombra suave de la gota sobre el vidrio */
    if(a<1&&y>3){float sh=A[k-3*W];c[0]*=1-.22f*sh;c[1]*=1-.22f*sh;c[2]*=1-.2f*sh;}
    if(a>0){int xl=x?k-1:k,xr=x<W-1?k+1:k,yu=y?k-W:k,yd=y<H-1?k+W:k;
      #define HH(q) (A[q]>0?Hh[q]:0)
      float gx=(HH(xr)-HH(xl))*.5f,gy=(HH(yd)-HH(yu))*.5f,g=sqrtf(gx*gx+gy*gy);if(g>1.25f){gx*=1.25f/g;gy*=1.25f/g;g=1.25f;}
      float K=300+230*g*g;float e[3];smp(le,x+gx*K,y+gy*K*1.15f+ -40,e);
      float edge=ss(.74f,1.2f,g);float sky=cla(gy*-1.f,0,1);
      for(int i=0;i<3;i++)e[i]=e[i]*(1.12f-.80f*edge*(1-.55f*sky));
      /* reflejo de la lámpara del living */
      float nz=1/sqrtf(1+g*g);float nx_=-gx*nz,ny_=-gy*nz;float sp=nx_*-.42f+ny_*-.46f+nz*.782f;sp=powf(cla(sp,0,1),240);e[0]+=235*sp;e[1]+=215*sp;e[2]+=180*sp;
      for(int i=0;i<3;i++)c[i]+=(e[i]-c[i])*a;}
    float vx=(x-W/2.f)/W,vy=(y-H/2.f)/H,vg=1-.62f*(vx*vx+vy*vy);
    for(int i=0;i<3;i++)out[3*k+i]=cla(c[i]*vg+.5f,0,255);}
}
static void rd(const char*n,unsigned char*b){FILE*f=fopen(n,"rb");fread(b,1,W*H*3,f);fclose(f);}
int main(int c,char**v){int pre=atoi(v[1]),n=atoi(v[2]),ev=atoi(v[3]);rd("clear.rgb",cl);rd("lens.rgb",le);rd("fog.rgb",fo);
  for(int i=0;i<W*H;i++){F[i]=1;G[i]=U();}
  for(int i=0;i<2600;i++)add(U()*W,U()*H,1.6f+3.4f*powf(U(),2.5f));for(int i=0;i<150;i++)add(U()*W,U()*H,6+9*U());
  for(int i=0;i<pre;i++){step();fogstep();}
  for(int i=0;i<n;i++){if(i==12){int a=add(W*.37f,70,19);d[a].hero=1;a=add(W*.60f,64,19);d[a].hero=1;}
    step();fogstep();if(i%ev==0){render();fwrite(out,1,sizeof out,stdout);}}}
