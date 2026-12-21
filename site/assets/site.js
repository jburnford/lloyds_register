/* shared: dark mode (the same key as jimclifford.ca), data loading, small helpers */
(function(){
  const root=document.documentElement, btn=document.getElementById('mode'); if(!btn) return;
  function sync(){const d=root.classList.contains('dark'); btn.textContent=d?'Light mode':'Dark mode'; btn.setAttribute('aria-pressed',d?'true':'false');}
  function set(d){root.classList.toggle('dark',d); try{localStorage.setItem('tube-mode',d?'dark':'light')}catch(e){} sync();}
  sync(); btn.onclick=()=>set(!root.classList.contains('dark'));
  addEventListener('keydown',e=>{if(e.key==='d'&&!e.metaKey&&!e.ctrlKey&&!e.altKey&&!/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) set(!root.classList.contains('dark'));});
})();
const LR={
  cache:{},
  json(p){return this.cache[p]||(this.cache[p]=fetch(p).then(r=>{if(!r.ok) throw new Error(p+': '+r.status); return r.json();}));},
  ships(){return this.json('data/ships.json').then(d=>d.rows);},          // [id,name,built,place,tons,first,last,volumes,tier,printed,status]
  places(){return this.json('data/places.json');},
  volumes(){return this.json('data/volumes.json');},
  ship(id){const n=parseInt(id.slice(3),10)%512; return this.json('data/e/'+String(n).padStart(3,'0')+'.json').then(d=>d[id]);},
  esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));},
  fmt(n){return n==null?'':Number(n).toLocaleString('en-GB');},
  tierName:{s:'strong',g:'good',w:'weak'},
  tier(t){t=(t||'w')[0]; return `<span class="tier ${t}" title="evidence of the ship's best link between volumes">${this.tierName[t]}</span>`;},
  key(s){return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9 ]+/g,'').replace(/\s+/g,' ').trim();},
  tiles(map){
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'&copy; OpenStreetMap contributors'}).addTo(map);
  },
  css(v){return getComputedStyle(document.documentElement).getPropertyValue(v).trim();}
};
