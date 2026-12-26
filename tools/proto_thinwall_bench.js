// 앱 워커의 이동(streaming) 단계: 지금(칸 벽) vs 면 벽(thin wall) 추가. 충돌은 동일. 같은 칸 수·스텝으로 시간 비교.
const gx=171,N=gx*gx,EX=[0,1,0,-1,0,1,-1,-1,1],EY=[0,0,1,0,-1,1,1,-1,-1],WT=[4/9,1/9,1/9,1/9,1/9,1/36,1/36,1/36,1/36],OPP=[0,3,4,1,2,7,8,5,6];
const solid=new Uint8Array(N); for(let i=0;i<N;i++){const x=i%gx,y=(i/gx)|0; solid[i]=(x>100&&y>90)?1:0;}
const WE=new Uint8Array(N),WS=new Uint8Array(N); for(let i=0;i<N;i++){const x=i%gx,y=(i/gx)|0; if(x==60&&y>20&&y<140)WE[i]=1; if(y==70&&x>20&&x<120)WS[i]=1;}
function face(x,y,d){ // d 0=E 1=S 2=W 3=N
  if(d==0)return x>=0&&x<gx&&y>=0&&y<gx&&WE[y*gx+x]; if(d==1)return x>=0&&x<gx&&y>=0&&y<gx&&WS[y*gx+x];
  if(d==2)return face(x-1,y,0); return face(x,y-1,1);}
function run(thin,steps){
  let f=new Float32Array(N*9),g=new Float32Array(N*9); for(let i=0;i<N;i++)for(let q=0;q<9;q++)f[i*9+q]=WT[q];
  const om=1.6,ux=new Float32Array(N),uy=new Float32Array(N); const t0=process.hrtime.bigint();
  // 링크 열림을 미리 계산해 비트마스크로 둔다(면 벽은 고정이므로 스텝마다 안 바뀜): 칸당 9비트
  let open=null; if(thin){open=new Uint16Array(N); for(let y=0;y<gx;y++)for(let x=0;x<gx;x++){let m=0;
    for(let q=0;q<9;q++){const dx=EX[q],dy=EY[q]; let ok=true;
      if(q>0){ if(dy==0)ok=!face(x,y,dx>0?0:2); else if(dx==0)ok=!face(x,y,dy>0?1:3);
        else{const a=dx>0?0:2,b=dy>0?1:3; ok=!face(x,y,a)&&!face(x+dx,y,b)&&!face(x,y,b)&&!face(x,y+dy,a);} }
      if(ok)m|=1<<q;} open[y*gx+x]=m;}}
  for(let s=0;s<steps;s++){
    for(let i=0;i<N;i++){if(solid[i])continue;const o=i*9;let r=0,mx=0,my=0;for(let q=0;q<9;q++){const v=f[o+q];r+=v;mx+=v*EX[q];my+=v*EY[q];}
      const u=mx/r,v=my/r,u2=1.5*(u*u+v*v);ux[i]=u;uy[i]=v;
      for(let q=0;q<9;q++){const e=3*(EX[q]*u+EY[q]*v);f[o+q]+=(WT[q]*r*(1+e+0.5*e*e-u2)-f[o+q])*om;}}
    for(let y=0;y<gx;y++)for(let x=0;x<gx;x++){const i=y*gx+x;if(solid[i])continue;const o=i*9;
      for(let q=0;q<9;q++){const nx=x+EX[q],ny=y+EY[q];if(nx<0||ny<0||nx>=gx||ny>=gx)continue;const j=ny*gx+nx;
        if(solid[j]||(thin&&!(open[i]>>q&1)))g[o+OPP[q]]=f[o+q];else g[j*9+q]=f[o+q];}}
    const t=f;f=g;g=t;}
  return Number(process.hrtime.bigint()-t0)/1e9;}
for(let k=0;k<2;k++){const a=run(false,300),b=run(true,300);console.log("현재",(a/300*2600).toFixed(1)+"초/구역(2600스텝 환산)","  면 벽",(b/300*2600).toFixed(1)+"초","  증가",((b/a-1)*100).toFixed(0)+"%");}
