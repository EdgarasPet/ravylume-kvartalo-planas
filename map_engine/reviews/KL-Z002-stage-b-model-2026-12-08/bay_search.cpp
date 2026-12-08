// B-stage north terminal bays only; exact rounded 6 m driving head.
// Local analytical comparison only; never edits map geometry.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <queue>
#include <string>
#include <vector>
using namespace std;
constexpr double PI=3.14159265358979323846, R=4.2, STEP=R*PI/30.0;
struct Rect {double x0,y0,x1,y1;};
struct Pose {double x,y,t;};
struct Node {Pose p;double g;int parent,dir;double d,k;int gears;};
struct Q {double f;int i;bool operator<(const Q&b)const{return f>b.f;}};
vector<Rect> obs; vector<array<double,2>> green;
Rect target; Pose goal; double south=20.05, width=14.9419131623; int maxnodes=250000,gear_limit=3,gear_states=4;
double wrap(double a){while(a<0)a+=2*PI;while(a>=2*PI)a-=2*PI;return a;}
double da(double a,double b){double d=abs(wrap(a)-wrap(b));return min(d,2*PI-d);}
Pose advance(Pose p,double d,double k){if(abs(k)<1e-12)return {p.x+d*cos(p.t),p.y+d*sin(p.t),p.t};double nt=p.t+d*k;return {p.x+(sin(nt)-sin(p.t))/k,p.y+(cos(p.t)-cos(nt))/k,wrap(nt)};}
bool overlap(Pose p,Rect q,double pad){
 double c=cos(p.t),s=sin(p.t),cx=p.x+1.35*c,cy=p.y+1.35*s;
 double dx=(q.x0+q.x1)/2-cx,dy=(q.y0+q.y1)/2-cy;
 double ax=(q.x1-q.x0)/2,ay=(q.y1-q.y0)/2,L=2.25+pad,W=.9+pad;
 if(abs(dx)>=ax+L*abs(c)+W*abs(s)-1e-10)return false;
 if(abs(dy)>=ay+L*abs(s)+W*abs(c)-1e-10)return false;
 if(abs(dx*c+dy*s)>=L+ax*abs(c)+ay*abs(s)-1e-10)return false;
 if(abs(-dx*s+dy*c)>=W+ax*abs(s)+ay*abs(c)-1e-10)return false;
 return true;
}
array<array<double,2>,4> corners(Pose p,double pad){
 array<array<double,2>,4>a;int i=0;double c=cos(p.t),s=sin(p.t);
 for(auto q:vector<array<double,2>>{{-.9-pad,-.9-pad},{3.6+pad,-.9-pad},{3.6+pad,.9+pad},{-.9-pad,.9+pad}})a[i++]={p.x+q[0]*c-q[1]*s,p.y+q[0]*s+q[1]*c};return a;
}
bool green_overlap(Pose p,double pad){
 auto a=corners(p,pad);vector<array<double,2>>axes{{cos(p.t),sin(p.t)},{-sin(p.t),cos(p.t)}};
 for(int i=0;i<(int)green.size();++i){auto u=green[i],v=green[(i+1)%green.size()];axes.push_back({u[1]-v[1],v[0]-u[0]});}
 for(auto ax:axes){double l1=1e9,h1=-1e9,l2=1e9,h2=-1e9;for(auto u:a){double z=u[0]*ax[0]+u[1]*ax[1];l1=min(l1,z);h1=max(h1,z);}for(auto u:green){double z=u[0]*ax[0]+u[1]*ax[1];l2=min(l2,z);h2=max(h2,z);}if(h1<=l2+1e-10||h2<=l1+1e-10)return false;}return true;
}
bool valid(Pose p,double pad=.14){
 double c=cos(p.t),s=sin(p.t),cx=p.x+1.35*c,cy=p.y+1.35*s;
 double hx=(2.25+pad)*abs(c)+(.9+pad)*abs(s),hy=(2.25+pad)*abs(s)+(.9+pad)*abs(c);
 if(cx-hx<.15||cx+hx>width-.15||cy-hy<0||cy+hy>south)return false;
 for(auto q:corners(p,pad)){
  if(q[1]<.85&&q[0]<1.0&&pow(q[0]-1.,2)+pow(q[1]-.85,2)>.85*.85+1e-10)return false;
  if(q[1]<.85&&q[0]>width-1.0&&pow(q[0]-(width-1.),2)+pow(q[1]-.85,2)>.85*.85+1e-10)return false;
 }
 for(auto q:obs)if(overlap(p,q,pad))return false;
 if(!green.empty()&&cx-hx<13.11&&cy+hy>5.04&&cy-hy<10.06&&green_overlap(p,pad))return false;
 return true;
}
bool edge(Pose p,double d,double k,double spacing=.085,double pad=.14){int n=ceil(abs(d)/spacing);for(int i=1;i<=n;++i)if(!valid(advance(p,d*i/n,k),pad))return false;return true;}
long key(Pose p,int dir,int gears){int x=round(p.x/.16),y=round(p.y/.16),t=((int)round(wrap(p.t)/(PI/60)))%120;return ((((long)x*140+y)*120+t)*2+(dir<0))*gear_states+(gear_states>1?gears:0);}
double heur(Pose p){return max(hypot(p.x-goal.x,p.y-goal.y),R*da(p.t,goal.t));}
bool reached(Pose p,bool parking){
 if(parking){
  if(hypot(p.x-goal.x,p.y-goal.y)>.25||abs(p.y-goal.y)>.075||da(p.t,goal.t)>.02)return false;
  for(auto q:corners(p,.1))if(q[0]<target.x0||q[0]>target.x1||q[1]<target.y0||q[1]>target.y1)return false;
 }else if(abs(p.x-goal.x)>.25||p.y<goal.y||p.y>goal.y+1||da(p.t,goal.t)>.02)return false;
 return true;
}
int main(int argc,char**argv){
 if(argc<4)return 2;
 string id=argv[1],mode=argv[2];int orientation=id=="W"?0:1;
 double head=6.,pitch=2.5995,west=4.9759803923,east=9.96593277,mid=(west+east)/2;
 south=20;maxnodes=500000;
 target=id=="W"?Rect{.15,head,west,head+pitch}:Rect{east,head,width-.15,head+pitch};
 obs.push_back({0,head+(id=="W"?pitch:0),west,south+1});
 obs.push_back({east,head+(id=="E"?pitch:0),width,south+1});
 double angle=orientation?PI:0,gx=(target.x0+target.x1)/2,gy=(target.y0+target.y1)/2;
 Pose parked={gx-1.35*cos(angle),gy,angle};
 bool parking=mode=="arrival";Pose start=parking?Pose{mid,head+8,1.5*PI}:parked;
 goal=parking?parked:Pose{mid,head+8,.5*PI};
 if(argc>=7&&!parking)start={stod(argv[4]),stod(argv[5]),stod(argv[6])};
 ofstream out(argv[3]);out<<setprecision(12);
 if(!valid(start)||!valid(goal)){out<<"{\"id\":\""<<id<<"\",\"mode\":\""<<mode<<"\",\"result\":\"invalid-endpoint\"}";return 1;}
 vector<float>best(160L*140*120*2*gear_states,1e30);vector<Node>nodes;nodes.reserve(maxnodes*4);priority_queue<Q>q;
 nodes.push_back({start,0,-1,1,0,0,0});best[key(start,1,0)]=0;q.push({2.0*heur(start),0});int win=-1,expanded=0;
 while(!q.empty()&&expanded<maxnodes){auto it=q.top();q.pop();Node n=nodes[it.i];long key0=key(n.p,n.dir,n.gears);if(n.g>best[key0]+1e-4)continue;expanded++;
  if(reached(n.p,parking)&&(parking||n.dir==1)){win=it.i;break;}
  for(int dir:{1,-1})for(double curve:{-1.,-.5,0.,.5,1.}){
   int gears=n.gears+(dir!=n.dir);if(gears>gear_limit)continue;
   double d=dir*STEP,k=curve/R;Pose p=advance(n.p,d,k);if(!edge(n.p,d,k))continue;
   long h=key(p,dir,gears);double g=n.g+STEP*(dir<0?1.12:1)+(.03*abs(curve))+(dir!=n.dir?2.0:0);
   if(g+1e-4>=best[h])continue;best[h]=g;int ni=nodes.size();nodes.push_back({p,g,it.i,dir,d,k,gears});q.push({g+2.0*heur(p),ni});
  }
 }
 out<<"{\"id\":\""<<id<<"\",\"mode\":\""<<mode<<"\",\"orientation\":"<<orientation<<",\"expanded\":"<<expanded<<",\"states\":"<<nodes.size()<<",\"result\":\""<<(win>=0?"witness-found":"search-exhausted")<<"\",\"south_limit_m\":"<<south;
 if(win>=0){vector<int>chain;for(int z=win;z>=0;z=nodes[z].parent)chain.push_back(z);reverse(chain.begin(),chain.end());
  bool dense=true;double length=0;int gears=0,last=1;out<<",\"poses\":[";
  for(int i=0;i<(int)chain.size();++i){Node n=nodes[chain[i]];if(i){out<<",";Node p=nodes[chain[i-1]];dense=dense&&edge(p.p,n.d,n.k,.01,.111);length+=abs(n.d);if(last&&last!=n.dir)gears++;last=n.dir;}out<<"["<<n.p.x<<","<<n.p.y<<","<<n.p.t<<"]";}out<<"],\"controls\":[";
  for(int i=1;i<(int)chain.size();++i){Node n=nodes[chain[i]];if(i>1)out<<",";out<<"["<<n.d<<","<<n.k<<"]";}out<<"],\"dense_validation\":"<<(dense?"true":"false")<<",\"length_m\":"<<length<<",\"gear_changes\":"<<gears;
 }out<<"}\n";cerr<<id<<" "<<mode<<" "<<(win>=0?"FOUND":"NO")<<" expanded="<<expanded<<"\n";return win<0;
}
