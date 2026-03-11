import { useEffect, useRef, useState, useCallback } from "react";
import * as THREE from "three";

function latLngToVec3(lat,lng,r=1){const phi=(90-lat)*(Math.PI/180);const theta=(lng+180)*(Math.PI/180);return new THREE.Vector3(-r*Math.sin(phi)*Math.cos(theta),r*Math.cos(phi),r*Math.sin(phi)*Math.sin(theta));}
function hexToRgb(hex){return[parseInt(hex.slice(1,3),16),parseInt(hex.slice(3,5),16),parseInt(hex.slice(5,7),16)];}

const ND=[
  {id:"na",name:"North America",lat:40,lng:-100,intensity:0.90,color:"#ff3333",glow:"#ff7777",category:"POLITICS & ECONOMY",stories:[{title:"Fed Signals Rate Pause as Core Inflation Cools to 2.1%",source:"Reuters",time:"12m ago",tag:"Economy"},{title:"Senate Advances Bipartisan AI Governance Bill",source:"Politico",time:"1h ago",tag:"Technology"},{title:"West Coast Port Workers Ratify Labor Agreement",source:"WSJ",time:"3h ago",tag:"Labor"}]},
  {id:"eu",name:"Europe",lat:50,lng:15,intensity:0.73,color:"#ff8800",glow:"#ffcc44",category:"GEOPOLITICS",stories:[{title:"ECB Delivers Surprise 50bps Cut Amid German Contraction",source:"FT",time:"28m ago",tag:"Economy"},{title:"NATO Reaffirms Eastern Flank Force Posture",source:"BBC",time:"2h ago",tag:"Defense"},{title:"French Coalition Collapses, Snap Elections Called",source:"Le Monde",time:"4h ago",tag:"Politics"}]},
  {id:"me",name:"Middle East",lat:27,lng:42,intensity:0.96,color:"#ff0000",glow:"#ff5555",category:"CONFLICT & DIPLOMACY",stories:[{title:"Ceasefire Talks Stall as Regional Proxy Tensions Surge",source:"Al Jazeera",time:"6m ago",tag:"Conflict"},{title:"Brent Crude Jumps 5.2% on Hormuz Disruption Fears",source:"Bloomberg",time:"40m ago",tag:"Energy"},{title:"GCC Opens Emergency Summit Session in Riyadh",source:"AP",time:"2h ago",tag:"Diplomacy"}]},
  {id:"cn",name:"China & East Asia",lat:35,lng:108,intensity:0.84,color:"#ff5500",glow:"#ff8844",category:"TRADE & TECHNOLOGY",stories:[{title:"PBOC Announces ¥2T Stimulus Targeting Property Sector",source:"SCMP",time:"18m ago",tag:"Economy"},{title:"Taiwan Strait Activity Reaches Five-Year High",source:"Reuters",time:"1h ago",tag:"Geopolitics"},{title:"China EV Exports Surpass Europe Total Production Q1",source:"Nikkei",time:"3h ago",tag:"Trade"}]},
  {id:"in",name:"South Asia",lat:22,lng:80,intensity:0.70,color:"#ffaa00",glow:"#ffcc44",category:"DEVELOPMENT",stories:[{title:"India Overtakes Japan as World's Third-Largest Economy",source:"IMF",time:"55m ago",tag:"Economy"},{title:"Record Monsoon Flooding Displaces 2M in Bangladesh",source:"Guardian",time:"2h ago",tag:"Climate"},{title:"Modi Unveils $400B Infrastructure Master Plan",source:"Hindu",time:"5h ago",tag:"Policy"}]},
  {id:"sa",name:"South America",lat:-15,lng:-58,intensity:0.52,color:"#aaff00",glow:"#ccff55",category:"ENVIRONMENT",stories:[{title:"Amazon Deforestation Drops to Decade Low Under New Law",source:"Nature",time:"2h ago",tag:"Environment"},{title:"Brazil Cuts Selic Rate to 9.75% to Spur Growth",source:"Reuters",time:"4h ago",tag:"Economy"},{title:"Argentina-IMF Agreement Finalised After Marathon Talks",source:"FT",time:"6h ago",tag:"Finance"}]},
  {id:"af",name:"Africa",lat:5,lng:22,intensity:0.62,color:"#00ffaa",glow:"#44ffcc",category:"SECURITY & TRADE",stories:[{title:"AfCFTA Records $380B Trade Volume Beating Forecasts",source:"AU",time:"3h ago",tag:"Trade"},{title:"UN Warns Sahel Security Entering Critical Phase",source:"UN",time:"4h ago",tag:"Security"},{title:"Kenya Becomes Africa's Largest Renewable Exporter",source:"IEA",time:"7h ago",tag:"Climate"}]},
  {id:"ru",name:"Russia & C. Asia",lat:58,lng:82,intensity:0.78,color:"#aa44ff",glow:"#cc88ff",category:"GEOPOLITICS & ENERGY",stories:[{title:"Ruble Recovers as Russia Deepens Yuan Trade Flows",source:"Reuters",time:"1h ago",tag:"Economy"},{title:"Trans-Caspian Pipeline Agreement Signed in Tashkent",source:"AP",time:"3h ago",tag:"Energy"},{title:"Arctic Shipping Lane Traffic Sets Monthly Record",source:"Lloyd's",time:"5h ago",tag:"Trade"}]},
  {id:"sea",name:"Southeast Asia",lat:10,lng:112,intensity:0.67,color:"#00ddff",glow:"#44eeff",category:"TRADE & FINANCE",stories:[{title:"ASEAN Digital Economy Framework Ratified by All 10",source:"Straits Times",time:"2h ago",tag:"Technology"},{title:"Philippines Secures Record $12B Foreign Investment",source:"CNBC",time:"3h ago",tag:"Finance"},{title:"Vietnam Surpasses Mexico as Top US Electronics Supplier",source:"Bloomberg",time:"5h ago",tag:"Trade"}]},
];

function drawEarth(c){
  const x=c.getContext('2d'),W=c.width,H=c.height;
  x.fillStyle='#020810';x.fillRect(0,0,W,H);
  const lp=[
    [[0.04,0.14],[0.09,0.09],[0.16,0.08],[0.22,0.11],[0.26,0.17],[0.28,0.28],[0.28,0.38],[0.24,0.45],[0.20,0.52],[0.16,0.56],[0.11,0.55],[0.08,0.48],[0.05,0.38],[0.04,0.25]],
    [[0.16,0.45],[0.20,0.43],[0.21,0.52],[0.17,0.58],[0.13,0.58],[0.14,0.52]],
    [[0.18,0.50],[0.25,0.46],[0.31,0.50],[0.33,0.60],[0.32,0.72],[0.27,0.84],[0.21,0.89],[0.17,0.80],[0.15,0.65],[0.16,0.54]],
    [[0.22,0.05],[0.29,0.02],[0.34,0.07],[0.32,0.17],[0.24,0.18]],
    [[0.44,0.10],[0.55,0.08],[0.60,0.14],[0.60,0.22],[0.56,0.28],[0.52,0.32],[0.47,0.30],[0.45,0.24],[0.44,0.18]],
    [[0.49,0.06],[0.54,0.05],[0.56,0.12],[0.52,0.16],[0.48,0.14]],
    [[0.44,0.28],[0.56,0.26],[0.62,0.34],[0.63,0.48],[0.60,0.62],[0.56,0.75],[0.51,0.84],[0.46,0.82],[0.42,0.70],[0.41,0.55],[0.43,0.40]],
    [[0.57,0.28],[0.64,0.26],[0.68,0.34],[0.65,0.44],[0.59,0.46],[0.57,0.38]],
    [[0.55,0.08],[0.70,0.05],[0.82,0.06],[0.92,0.12],[0.95,0.22],[0.92,0.35],[0.85,0.46],[0.78,0.52],[0.70,0.56],[0.62,0.52],[0.59,0.44],[0.58,0.34],[0.57,0.24],[0.57,0.14]],
    [[0.64,0.36],[0.72,0.36],[0.76,0.46],[0.72,0.58],[0.67,0.56],[0.63,0.46]],
    [[0.75,0.42],[0.84,0.38],[0.88,0.46],[0.84,0.54],[0.77,0.52]],
    [[0.73,0.60],[0.86,0.58],[0.91,0.66],[0.90,0.76],[0.84,0.82],[0.75,0.82],[0.70,0.74],[0.70,0.66]],
    [[0.87,0.20],[0.90,0.16],[0.93,0.22],[0.91,0.30],[0.87,0.28]],
    [[0.62,0.58],[0.65,0.54],[0.67,0.65],[0.64,0.72],[0.61,0.68]],
  ];
  lp.forEach(p=>{
    x.beginPath();x.moveTo(p[0][0]*W,p[0][1]*H);
    for(let i=1;i<p.length;i++)x.lineTo(p[i][0]*W,p[i][1]*H);
    x.closePath();
    const g=x.createLinearGradient(0,0,W*0.3,H);
    g.addColorStop(0,'#1e4030');g.addColorStop(0.5,'#163328');g.addColorStop(1,'#0e2018');
    x.fillStyle=g;x.fill();x.strokeStyle='rgba(40,180,110,0.2)';x.lineWidth=1.5;x.stroke();
  });
}

function drawHeat(c,t){
  const x=c.getContext('2d'),W=c.width,H=c.height;
  x.clearRect(0,0,W,H);x.globalCompositeOperation='screen';
  ND.forEach(r=>{
    const u=(r.lng+180)/360,v=(90-r.lat)/180,px=u*W,py=v*H;
    const pulse=Math.sin(t*0.0018+r.lat*0.3)*0.22+0.78;
    const rad=(r.intensity*88+28)*pulse;
    const [rr,g,b]=hexToRgb(r.color);
    const gr=x.createRadialGradient(px,py,0,px,py,rad);
    gr.addColorStop(0,`rgba(${rr},${g},${b},${0.65*pulse})`);
    gr.addColorStop(0.35,`rgba(${rr},${g},${b},${0.28*pulse})`);
    gr.addColorStop(0.7,`rgba(${rr},${g},${b},${0.07*pulse})`);
    gr.addColorStop(1,`rgba(${rr},${g},${b},0)`);
    x.fillStyle=gr;x.fillRect(px-rad,py-rad,rad*2,rad*2);
  });
  x.globalCompositeOperation='source-over';
}

export default function App(){
  const mnt=useRef(null),gg=useRef(null),hs=useRef([]),ren=useRef(null),cam=useRef(null);
  const hmc=useRef(null),hmt=useRef(null),raf=useRef(null);
  const drag=useRef(false),prev=useRef({x:0,y:0}),mdn=useRef({x:0,y:0}),vel=useRef({x:0,y:0}),auto=useRef(true);
  const rc=useRef(new THREE.Raycaster()),m2=useRef(new THREE.Vector2());
  const [sel,setSel]=useState(null),[open,setOpen]=useState(false),[hov,setHov]=useState(null),[now,setNow]=useState('');

  useEffect(()=>{
    const f=()=>new Date().toISOString().replace('T',' ').slice(0,19);
    setNow(f());const iv=setInterval(()=>setNow(f()),1000);return()=>clearInterval(iv);
  },[]);

  useEffect(()=>{
    const el=mnt.current;if(!el)return;
    const W=el.clientWidth,H=el.clientHeight;
    const scene=new THREE.Scene();
    const camera=new THREE.PerspectiveCamera(42,W/H,0.1,1000);camera.position.z=3;cam.current=camera;
    const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
    renderer.setSize(W,H);renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    el.appendChild(renderer.domElement);ren.current=renderer;

    const sp=new Float32Array(9000);for(let i=0;i<9000;i++)sp[i]=(Math.random()-0.5)*200;
    const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.BufferAttribute(sp,3));
    scene.add(new THREE.Points(sg,new THREE.PointsMaterial({color:0xffffff,size:0.055,transparent:true,opacity:0.6})));

    const globe=new THREE.Group();globe.rotation.y=Math.PI*0.6;scene.add(globe);gg.current=globe;

    const ec=document.createElement('canvas');ec.width=2048;ec.height=1024;drawEarth(ec);
    globe.add(new THREE.Mesh(new THREE.SphereGeometry(1,80,80),new THREE.MeshPhongMaterial({map:new THREE.CanvasTexture(ec),specular:new THREE.Color(0x224466),shininess:22,emissive:new THREE.Color(0x020a14)})));

    const hc=document.createElement('canvas');hc.width=2048;hc.height=1024;hmc.current=hc;
    const ht=new THREE.CanvasTexture(hc);hmt.current=ht;
    globe.add(new THREE.Mesh(new THREE.SphereGeometry(1.003,80,80),new THREE.MeshBasicMaterial({map:ht,transparent:true,opacity:0.82,blending:THREE.AdditiveBlending,depthWrite:false})));

    const gm=new THREE.LineBasicMaterial({color:0x1a3a5a,transparent:true,opacity:0.18});
    for(let lat=-60;lat<=60;lat+=30){const p=[];for(let ln=0;ln<=360;ln+=3)p.push(latLngToVec3(lat,ln-180,1.005));globe.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(p),gm));}
    for(let ln=0;ln<360;ln+=30){const p=[];for(let lat=-90;lat<=90;lat+=3)p.push(latLngToVec3(lat,ln-180,1.005));globe.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(p),gm));}

    scene.add(new THREE.Mesh(new THREE.SphereGeometry(1.16,64,64),new THREE.MeshPhongMaterial({color:0x1a44bb,transparent:true,opacity:0.09,side:THREE.BackSide})));
    scene.add(new THREE.AmbientLight(0x223355,2.2));
    const sun=new THREE.DirectionalLight(0xffffff,2.0);sun.position.set(5,3,5);scene.add(sun);
    scene.add(Object.assign(new THREE.DirectionalLight(0x4488ff,0.5),{position:new THREE.Vector3(-4,0,-3)}));

    hs.current=[];
    ND.forEach(r=>{
      const pos=latLngToVec3(r.lat,r.lng,1.018);
      const [rr,g,b]=hexToRgb(r.color);const col=new THREE.Color(rr/255,g/255,b/255);
      const core=new THREE.Mesh(new THREE.SphereGeometry(0.024,16,16),new THREE.MeshBasicMaterial({color:col}));
      core.position.copy(pos);core.userData={rid:r.id};globe.add(core);hs.current.push(core);
      [0.032,0.050].forEach((inn,ri)=>{
        const ring=new THREE.Mesh(new THREE.RingGeometry(inn,inn+0.013,32),new THREE.MeshBasicMaterial({color:col,transparent:true,opacity:ri===0?0.55:0.28,side:THREE.DoubleSide}));
        ring.position.copy(pos);ring.lookAt(pos.clone().multiplyScalar(3));ring.userData={ir:true,ph:Math.random()*Math.PI*2,ot:ri===1};globe.add(ring);
      });
      globe.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([pos.clone(),pos.clone().multiplyScalar(1+r.intensity*0.09)]),new THREE.LineBasicMaterial({color:col,transparent:true,opacity:0.4})));
    });

    let t=0;
    const anim=()=>{
      raf.current=requestAnimationFrame(anim);t++;
      if(!drag.current){
        if(auto.current)globe.rotation.y+=0.0016;
        else{globe.rotation.y+=vel.current.y;globe.rotation.x+=vel.current.x;vel.current.x*=0.93;vel.current.y*=0.93;}
        globe.rotation.x=Math.max(-0.65,Math.min(0.65,globe.rotation.x));
      }
      globe.children.forEach(c=>{if(c.userData.ir){const p=Math.sin(t*0.04+c.userData.ph)*0.5+0.5;c.material.opacity=c.userData.ot?p*0.28:p*0.52+0.08;c.scale.setScalar(1+(c.userData.ot?p*0.52:p*0.24));}});
      if(t%2===0&&hmc.current&&hmt.current){drawHeat(hmc.current,t*16);hmt.current.needsUpdate=true;}
      renderer.render(scene,camera);
    };
    anim();

    const onR=()=>{const W=el.clientWidth,H=el.clientHeight;camera.aspect=W/H;camera.updateProjectionMatrix();renderer.setSize(W,H);};
    window.addEventListener('resize',onR);
    return()=>{cancelAnimationFrame(raf.current);window.removeEventListener('resize',onR);renderer.dispose();if(el.contains(renderer.domElement))el.removeChild(renderer.domElement);};
  },[]);

  const onMD=useCallback(e=>{drag.current=true;auto.current=false;vel.current={x:0,y:0};prev.current={x:e.clientX,y:e.clientY};mdn.current={x:e.clientX,y:e.clientY};mnt.current&&(mnt.current.style.cursor='grabbing');},[]);
  const onMM=useCallback(e=>{
    if(drag.current&&gg.current){const dx=e.clientX-prev.current.x,dy=e.clientY-prev.current.y;vel.current={x:dy*0.005,y:dx*0.005};gg.current.rotation.y+=dx*0.005;gg.current.rotation.x=Math.max(-0.65,Math.min(0.65,gg.current.rotation.x+dy*0.005));prev.current={x:e.clientX,y:e.clientY};}
    else if(!drag.current&&mnt.current&&cam.current){const r=mnt.current.getBoundingClientRect();m2.current.x=((e.clientX-r.left)/r.width)*2-1;m2.current.y=-((e.clientY-r.top)/r.height)*2+1;rc.current.setFromCamera(m2.current,cam.current);const h=rc.current.intersectObjects(hs.current);if(h.length){setHov(h[0].object.userData.rid);mnt.current.style.cursor='pointer';}else{setHov(null);mnt.current.style.cursor='grab';}}
  },[]);
  const onMU=useCallback(e=>{
    drag.current=false;mnt.current&&(mnt.current.style.cursor='grab');
    if(Math.abs(e.clientX-mdn.current.x)<5&&Math.abs(e.clientY-mdn.current.y)<5&&mnt.current&&cam.current){
      const r=mnt.current.getBoundingClientRect();m2.current.x=((e.clientX-r.left)/r.width)*2-1;m2.current.y=-((e.clientY-r.top)/r.height)*2+1;
      rc.current.setFromCamera(m2.current,cam.current);const h=rc.current.intersectObjects(hs.current);
      if(h.length){const reg=ND.find(r=>r.id===h[0].object.userData.rid);if(reg){setSel(reg);setOpen(true);auto.current=false;}}
    }
  },[]);

  const close=()=>{setOpen(false);setTimeout(()=>setSel(null),380);auto.current=true;};
  const iLbl=v=>v>0.85?'CRITICAL':v>0.70?'HIGH':v>0.55?'MODERATE':'LOW';
  const iClr=v=>v>0.85?'#ff2222':v>0.70?'#ff8800':v>0.55?'#ffcc00':'#00ff88';

  return(
    <div style={{width:'100vw',height:'100vh',background:'radial-gradient(ellipse at 40% 35%,#060d20,#010307)',overflow:'hidden',position:'relative',userSelect:'none'}}>
      <style>{`@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Orbitron:wght@700;900&display=swap');*{box-sizing:border-box}::-webkit-scrollbar{width:3px}::-webkit-scrollbar-thumb{background:#1a3a5a}@keyframes blink{0%,100%{opacity:1}50%{opacity:0.2}}@keyframes fu{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}@keyframes gp{0%,100%{text-shadow:0 0 8px #4af}50%{text-shadow:0 0 22px #4af}}.sc:hover{background:rgba(68,170,255,0.08)!important}`}</style>

      <div ref={mnt} style={{position:'absolute',inset:0,cursor:'grab'}}
        onMouseDown={onMD} onMouseMove={onMM} onMouseUp={onMU}
        onMouseLeave={()=>{drag.current=false;mnt.current&&(mnt.current.style.cursor='grab');}}
        onTouchStart={e=>{const t=e.touches[0];drag.current=true;auto.current=false;vel.current={x:0,y:0};prev.current={x:t.clientX,y:t.clientY};mdn.current={x:t.clientX,y:t.clientY};}}
        onTouchMove={e=>{if(!gg.current)return;const t=e.touches[0];const dx=t.clientX-prev.current.x,dy=t.clientY-prev.current.y;vel.current={x:dy*0.005,y:dx*0.005};gg.current.rotation.y+=dx*0.005;gg.current.rotation.x=Math.max(-0.65,Math.min(0.65,gg.current.rotation.x+dy*0.005));prev.current={x:t.clientX,y:t.clientY};}}
        onTouchEnd={()=>{drag.current=false;}}/>

      <div style={{position:'absolute',top:0,left:0,right:0,zIndex:10,padding:'14px 22px',background:'linear-gradient(to bottom,rgba(1,3,10,0.95),transparent)',display:'flex',alignItems:'flex-start',justifyContent:'space-between',gap:'12px',pointerEvents:'none'}}>
        <div>
          <div style={{fontFamily:'Share Tech Mono,monospace',fontSize:'7px',letterSpacing:'4px',color:'#4af',marginBottom:'2px'}}>◈ LIVE GLOBAL INTELLIGENCE FEED</div>
          <div style={{fontFamily:'Orbitron,monospace',fontSize:'22px',fontWeight:900,letterSpacing:'3px',color:'#fff',animation:'gp 4s ease infinite'}}>TERRA<span style={{color:'#4af'}}>PULSE</span></div>
        </div>
        <div style={{display:'flex',flexWrap:'wrap',gap:'6px 12px',maxWidth:'420px',justifyContent:'flex-end',pointerEvents:'all'}}>
          {ND.map(r=>(
            <div key={r.id} onClick={()=>{setSel(r);setOpen(true);auto.current=false;}} style={{display:'flex',alignItems:'center',gap:'4px',opacity:hov===r.id?1:0.5,cursor:'pointer',transition:'opacity 0.15s'}}>
              <div style={{width:6,height:6,borderRadius:'50%',background:r.color,boxShadow:`0 0 6px ${r.color}`}}/>
              <span style={{fontSize:'7px',letterSpacing:'1px',color:'#9ab',fontFamily:'Share Tech Mono,monospace'}}>{r.name.split(' ')[0].toUpperCase()}</span>
            </div>
          ))}
        </div>
      </div>

      <div style={{position:'absolute',left:'14px',top:'50%',transform:'translateY(-50%)',zIndex:10,display:'flex',flexDirection:'column',alignItems:'center',gap:'10px',pointerEvents:'none'}}>
        {[['CRITICAL','#ff2222'],['HIGH','#ff8800'],['MOD','#ffcc00'],['LOW','#00ff88']].map(([l,c])=>(
          <div key={l} style={{display:'flex',alignItems:'center',gap:'5px'}}>
            <div style={{width:6,height:6,borderRadius:'50%',background:c,boxShadow:`0 0 6px ${c}`}}/>
            <span style={{fontSize:'5px',letterSpacing:'1px',color:'#445',fontFamily:'Share Tech Mono,monospace'}}>{l}</span>
          </div>
        ))}
      </div>

      <div style={{position:'absolute',bottom:0,left:0,right:0,zIndex:10,padding:'10px 22px',background:'linear-gradient(to top,rgba(1,3,10,0.95),transparent)',display:'flex',alignItems:'center',gap:'12px',fontSize:'7px',letterSpacing:'2px',color:'#445',fontFamily:'Share Tech Mono,monospace',pointerEvents:'none'}}>
        <span style={{color:'#4af',display:'flex',alignItems:'center',gap:'4px'}}><span style={{animation:'blink 1.1s infinite'}}>●</span>9 REGIONS LIVE</span>
        <span>| CLICK HOTSPOT · DRAG TO ROTATE |</span>
        <span style={{marginLeft:'auto',color:'#4af'}}>{now} UTC</span>
      </div>

      <div style={{position:'absolute',top:0,right:0,bottom:0,width:'360px',background:'rgba(2,5,14,0.97)',borderLeft:'1px solid rgba(68,170,255,0.15)',transform:open?'translateX(0)':'translateX(100%)',transition:'transform 0.36s cubic-bezier(0.16,1,0.3,1)',zIndex:20,display:'flex',flexDirection:'column'}}>
        {sel&&(<>
          <div style={{padding:'18px 20px',borderBottom:'1px solid rgba(68,170,255,0.1)',background:`linear-gradient(135deg,rgba(${hexToRgb(sel.color).join(',')},0.12),transparent 60%)`,flexShrink:0}}>
            <button onClick={close} style={{background:'none',border:'none',cursor:'pointer',color:'#4af',fontSize:'8px',letterSpacing:'3px',marginBottom:'12px',padding:0,fontFamily:'Share Tech Mono,monospace'}}>← BACK TO GLOBE</button>
            <div style={{display:'flex',alignItems:'center',gap:'8px',marginBottom:'5px'}}>
              <div style={{width:8,height:8,borderRadius:'50%',background:sel.color,boxShadow:`0 0 12px ${sel.color}`}}/>
              <span style={{fontSize:'6px',letterSpacing:'3px',color:sel.color,fontFamily:'Orbitron,monospace'}}>{sel.category}</span>
            </div>
            <div style={{fontFamily:'Orbitron,monospace',fontSize:'15px',fontWeight:700,color:'#eef',marginBottom:'12px'}}>{sel.name}</div>
            <div style={{display:'flex',alignItems:'center',gap:'8px'}}>
              <div style={{flex:1,height:'3px',background:'rgba(255,255,255,0.05)',borderRadius:2}}>
                <div style={{height:'100%',borderRadius:2,width:`${sel.intensity*100}%`,background:`linear-gradient(to right,${sel.color},${sel.glow})`,boxShadow:`0 0 7px ${sel.color}88`}}/>
              </div>
              <span style={{fontSize:'7px',color:iClr(sel.intensity),fontFamily:'Share Tech Mono,monospace',flexShrink:0}}>{iLbl(sel.intensity)} {Math.round(sel.intensity*100)}%</span>
            </div>
          </div>
          <div style={{flex:1,overflowY:'auto',padding:'12px 16px'}}>
            <div style={{fontSize:'6px',letterSpacing:'4px',color:'#4af',marginBottom:'10px',fontFamily:'Orbitron,monospace'}}>TOP STORIES</div>
            {sel.stories.map((s,i)=>(
              <div key={i} className="sc" style={{padding:'10px 12px',marginBottom:'7px',background:'rgba(68,170,255,0.02)',border:'1px solid rgba(68,170,255,0.08)',borderRadius:3,transition:'background 0.15s',animation:`fu 0.3s ease ${i*0.06}s both`}}>
                <div style={{fontSize:'6px',letterSpacing:'2px',color:sel.color,marginBottom:'4px',fontFamily:'Orbitron,monospace'}}>{s.tag}</div>
                <div style={{color:'#ccd',fontSize:'11px',lineHeight:'1.55',marginBottom:'8px',fontFamily:'Share Tech Mono,monospace'}}>{s.title}</div>
                <div style={{display:'flex',justifyContent:'space-between',fontSize:'7px',fontFamily:'Share Tech Mono,monospace'}}>
                  <span style={{color:'#4af',opacity:0.7}}>{s.source}</span><span style={{color:'#445'}}>{s.time}</span>
                </div>
              </div>
            ))}
            <div style={{marginTop:'14px',paddingTop:'12px',borderTop:'1px solid rgba(68,170,255,0.07)'}}>
              <div style={{fontSize:'6px',letterSpacing:'3px',color:'#445',marginBottom:'8px',fontFamily:'Orbitron,monospace'}}>OTHER REGIONS</div>
              {ND.filter(r=>r.id!==sel.id).map(r=>(
                <div key={r.id} onClick={()=>setSel(r)} style={{display:'flex',alignItems:'center',gap:'8px',padding:'6px 7px',marginBottom:'2px',cursor:'pointer',borderRadius:2,transition:'background 0.12s'}}
                  onMouseEnter={e=>e.currentTarget.style.background='rgba(68,170,255,0.05)'}
                  onMouseLeave={e=>e.currentTarget.style.background='transparent'}>
                  <div style={{width:5,height:5,borderRadius:'50%',background:r.color,flexShrink:0}}/>
                  <span style={{flex:1,fontSize:'8px',color:'#778',fontFamily:'Share Tech Mono,monospace'}}>{r.name}</span>
                  <div style={{width:'38px',height:'2px',background:'rgba(255,255,255,0.05)',borderRadius:1}}><div style={{height:'100%',borderRadius:1,width:`${r.intensity*100}%`,background:r.color}}/></div>
                  <span style={{fontSize:'7px',color:iClr(r.intensity),fontFamily:'Share Tech Mono,monospace',width:'14px',textAlign:'right'}}>{Math.round(r.intensity*100)}</span>
                </div>
              ))}
            </div>
          </div>
          <div style={{padding:'9px 20px',borderTop:'1px solid rgba(68,170,255,0.07)',display:'flex',justifyContent:'space-between',fontSize:'6px',color:'#334',letterSpacing:'2px',fontFamily:'Share Tech Mono,monospace',flexShrink:0}}>
            <span>TERRAPULSE LIVE</span>
            <span style={{color:'#4af',display:'flex',alignItems:'center',gap:'4px'}}><span style={{animation:'blink 1.2s infinite'}}>●</span>STREAMING</span>
          </div>
        </>)}
      </div>
    </div>
  );
}
