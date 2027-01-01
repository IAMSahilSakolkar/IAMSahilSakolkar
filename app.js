const $=s=>document.querySelector(s),el=(t,txt,p)=>{const e=document.createElement(t);if(txt!=null)e.textContent=txt;p&&p.append(e);return e};
const calm=matchMedia("(prefers-reduced-motion: reduce)").matches,pick=s=>s[Math.random()*s.length|0];
// decryption headline
const box=$("#cipher");$("#scr").textContent=$("#dec").textContent.replace(/\S/g,()=>pick("{}[]/*-+#\\<>_"));
let px=120,py=30;const spot=(x,y)=>{px=x;py=y;box.style.setProperty("--x",x+"px");box.style.setProperty("--y",y+"px")};spot(px,py);
const move=e=>{const r=box.getBoundingClientRect();spot(e.clientX-r.left,e.clientY-r.top)};box.onpointermove=box.onpointerdown=move;
box.onkeydown=e=>{const d={ArrowLeft:[-30,0],ArrowRight:[30,0],ArrowUp:[0,-30],ArrowDown:[0,30]}[e.key];if(d){e.preventDefault();spot(px+d[0],py+d[1])}};
// active nav
const io=new IntersectionObserver(a=>a.forEach(x=>{if(x.isIntersecting)document.querySelectorAll("nav a").forEach((l,i)=>l.classList.toggle("act",i&&l.hash==="#"+x.target.id))}),{rootMargin:"-40% 0px -55%"});
document.querySelectorAll("section").forEach(s=>io.observe(s));
// quotes
let q=0;const quote=()=>$("#quote").textContent=CONFIG.quotes.length?CONFIG.quotes[q++%CONFIG.quotes.length]:"> awaiting first log entry_";quote();setInterval(quote,6000);
CONFIG.progress.forEach(p=>{el("p",`${p.name}: ${p.percent}% (manual)`,$("#progress"));const b=el("progress",null,$("#progress"));b.max=100;b.value=p.percent});
if(!CONFIG.progress.length)el("p","Development progress (manual): no entries yet.",$("#progress"));
async function load(){
 try{const r=await fetch("data.json");if(r.ok){const d=await r.json();if(d.repos)return d}}catch{}
 try{const key="sos",c=JSON.parse(sessionStorage.getItem(key));if(c)return c;
  const r=await fetch(`https://api.github.com/users/${CONFIG.user}/repos?per_page=100`);if(!r.ok)throw 0;
  const d={repos:(await r.json()).filter(x=>!/gesture/i.test(x.name+x.description)),days:[]};sessionStorage.setItem(key,JSON.stringify(d));return d}catch{return{repos:null,days:[]}}
}
function projects(repos){
 const own=(repos||[]).filter(r=>!r.fork&&r.name!==CONFIG.user),used=CONFIG.projects.map(p=>p.repo.toLowerCase());
 const all=[...CONFIG.projects.map(p=>({...p,r:own.find(r=>r.name.toLowerCase()===p.repo.toLowerCase())})),...own.filter(r=>!used.includes(r.name.toLowerCase())).map(r=>({title:r.name,r,status:"Not set",stack:[]}))];
 all.forEach((p,n)=>{const d=el("details",null,$("#list"));d.id="p"+n;el("summary",p.title,d);
  el("p",p.r?.description||p.description||"No description yet.",d);
  el("p",`Status (manual): ${p.status}. Stack: ${[...new Set([p.r?.language,...p.stack].filter(Boolean))].join(", ")||"not listed"}`,d);
  if(p.r){el("p",`${p.r.stargazers_count} stars, ${p.r.forks_count} forks, last push ${p.r.pushed_at.slice(0,10)}`,d);el("a","Repository",d).href=p.r.html_url;
   if(p.r.homepage?.startsWith("https://")){d.append(" ");el("a","Live preview",d).href=p.r.homepage}}
  else el("p","No public repository linked.",d);
  // each title seeds its own character set and pattern
  const h=[...p.title].reduce((a,c)=>a*31+c.charCodeAt(0)>>>0,7),sets=["01<>","#@%&","{}[]","/\\|-","*+01"],set=sets[h%5];
  const grid=()=>Array.from({length:9},(_,y)=>Array.from({length:21},(_,x)=>{const X=x-10,Y=(y-4)*2,v=[Math.abs(X)+Math.abs(Y),Math.max(Math.abs(X),Math.abs(Y)),X*X+Y*Y>>3,X+Y+40,X*Y+90][h%5];return v%4<2?pick(set):" "}).join("")).join("\n");
  const a=el("a",null,$("#matrix"));a.href="#p"+n;const t=el("span",grid()+"\n\n"+p.title.slice(0,21),a);a.onclick=()=>d.open=true;
  let hot=false;a.onpointerenter=()=>hot=true;a.onpointerleave=()=>hot=false;let k=0;
  if(!calm)setInterval(()=>{if(hot||++k%8==0)t.textContent=grid()+"\n\n"+p.title.slice(0,21)},150);
 });
}
function arsenal(repos){
 const a={"Programming Languages":[...new Set((repos||[]).map(r=>r.language).filter(Boolean))],...CONFIG.arsenal};
 for(const[k,v]of Object.entries(a)){el("dt",k,$("#tech"));const d=el("dd",v.join(", ")||"To be added",$("#tech"));if(!v.length)d.className="todo"}
}
function chart(repos,days){
 const count=(a,key,val)=>a.reduce((m,x)=>(m[key(x)]=(m[key(x)]||0)+val(x),m),{});
 const monday=s=>{const d=new Date(s);d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);return d.toISOString().slice(0,10)};
 let view="Contributions",range=12;
 const data=()=>{const since=new Date();since.setMonth(since.getMonth()-range);const ds=days.filter(d=>new Date(d.date)>=since);
  if(view==="Contributions")return ds.map((d,i)=>[d.date,d.count,(i/7|0),i%7]);
  let m={};if(view==="Weekly")m=count(ds,d=>monday(d.date),d=>d.count);if(view==="Monthly")m=count(ds,d=>d.date.slice(0,7),d=>d.count);
  if(view==="Languages")m=count((repos||[]).filter(r=>r.language&&!r.fork),r=>r.language,()=>1);
  if(view==="Growth"){let t=0;for(const[k,v]of Object.entries(count(repos||[],r=>r.created_at.slice(0,7),()=>1)).sort())m[k]=t+=v}
  return Object.entries(m).map(([k,v],i)=>[k,v,i,3])};
 if(!window.THREE){$("#scene").textContent="3D library could not load.";return}
 let R;try{R=new THREE.WebGLRenderer({antialias:true,alpha:true})}catch{$("#scene").textContent="WebGL is unavailable.";return}
 const host=$("#scene"),S=new THREE.Scene,C=new THREE.PerspectiveCamera(40,1,.1,500),G=new THREE.Group;host.prepend(R.domElement);
 const L=new THREE.DirectionalLight(0xffffff,.8);L.position.set(5,10,7);S.add(G,L,new THREE.AmbientLight(0xffffff,.55));
 let zoom=1,yaw=-.35,pitch=.55,drag,size=20,grow=0;
 const draw=()=>{const w=host.clientWidth;R.setSize(w,420);C.aspect=w/420;C.updateProjectionMatrix();const dist=size*1.5*Math.max(1,1.6/C.aspect)*zoom;C.position.set(0,dist*Math.sin(pitch),dist*Math.cos(pitch));C.lookAt(0,1,0);G.rotation.y=yaw;R.render(S,C)};
 const anim=()=>{grow=calm?1:Math.min(1,grow+.05);G.scale.y=grow;draw();if(grow<1)requestAnimationFrame(anim)};
 const build=()=>{G.clear();const a=data(),max=Math.max(1,...a.map(x=>x[1])),cols=a.length?a[a.length-1][2]+1:1;size=Math.max(10,cols*.7);
  a.forEach(([k,v,x,z])=>{const h=v?.3+v/max*6:.1,m=new THREE.Mesh(new THREE.BoxGeometry(.75,h,.75),new THREE.MeshLambertMaterial({color:v?0xB5122A:0x343434}));m.position.set(x-(cols-1)/2,h/2,z-3);m.userData=`${k}: ${v}`;G.add(m)});
  $("#tip").style.display="none";grow=0;anim();if(!a.length)el("small","",null)};
 const ray=new THREE.Raycaster,hover=e=>{const r=R.domElement.getBoundingClientRect();ray.setFromCamera({x:(e.clientX-r.left)/r.width*2-1,y:1-(e.clientY-r.top)/r.height*2},C);const h=ray.intersectObjects(G.children)[0],t=$("#tip");t.style.display=h?"block":"none";if(h){t.textContent=h.object.userData;t.style.left=Math.min(e.clientX-r.left+12,r.width-170)+"px";t.style.top=e.clientY-r.top+"px"}};
 const cv=R.domElement;cv.onpointerdown=e=>{drag=[e.clientX,e.clientY];cv.setPointerCapture(e.pointerId);hover(e)};cv.onpointerup=()=>drag=null;
 cv.onpointermove=e=>{if(drag){yaw+=(e.clientX-drag[0])*.008;pitch=Math.min(1.3,Math.max(.1,pitch+(e.clientY-drag[1])*.005));drag=[e.clientX,e.clientY];draw()}hover(e)};
 cv.addEventListener("wheel",e=>{if(e.ctrlKey){e.preventDefault();zoom=Math.min(2,Math.max(.5,zoom+e.deltaY*.005));draw()}},{passive:false});
 const tabs=(id,items,on)=>items.forEach(([label,v],i)=>{const b=el("button",label,$(id));b.ariaPressed=i===0;b.onclick=()=>{[...$(id).children].forEach(c=>c.ariaPressed=c===b);on(v);build()}});
 tabs("#views",["Contributions","Weekly","Monthly","Growth","Languages"].map(v=>[v,v]),v=>view=v);tabs("#range",[["12 months",12],["6 months",6],["3 months",3]],v=>range=v);
 addEventListener("resize",draw);build();
}
load().then(({repos,days,commits,total})=>{
 $("#stats").textContent=repos?`GitHub: ${repos.length} public repos, ${repos.reduce((s,r)=>s+r.stargazers_count,0)} stars, ${repos.reduce((s,r)=>s+r.forks_count,0)} forks, ${commits??"unavailable"} commits and ${total??"unavailable"} contributions (past year)`+(days.length?"":". Contribution graphs appear after the first sync."):"GitHub data unavailable right now.";
 projects(repos);arsenal(repos);chart(repos,days);
});
// terminal
const go=id=>$("#"+id).scrollIntoView(),hist=[];let at=0;
const cmds={help:()=>"help, about, projects, arsenal, github, contact, clear",about:()=>(go("about"),"AI/ML student and developer. Opening Mission Profile."),projects:()=>(go("projects"),"Opening Project Command Center."),arsenal:()=>(go("arsenal"),"Opening Tech Arsenal."),github:()=>(go("analytics"),"github.com/"+CONFIG.user),contact:()=>"sahilsakolkar000@gmail.com"};
$("#cmd").onkeydown=e=>{const i=e.target;if(e.key==="ArrowUp"||e.key==="ArrowDown"){e.preventDefault();at=Math.max(0,Math.min(hist.length,at+(e.key==="ArrowUp"?-1:1)));i.value=hist[at]||""}
 if(e.key!=="Enter")return;const c=i.value.trim().toLowerCase();i.value="";if(!c)return;hist.push(c);at=hist.length;const log=$("#log");
 if(c==="clear"){log.textContent="";return}
 const out=Object.hasOwn(cmds,c)?cmds[c]():`Unknown command: ${c}. Type help.`;el("div","> "+c,log);const line=el("div","",log);let n=0;
 const type=()=>{line.textContent=out.slice(0,n+=calm?out.length:2);log.scrollTop=log.scrollHeight;if(n<out.length)setTimeout(type,16)};type()};
