/* DuSol : comportements du site. Chaque module ne s'active que si ses éléments sont présents dans la page. */
(function(){
  "use strict";
  var calme=matchMedia("(prefers-reduced-motion: reduce)").matches;
  var dpr=Math.min(devicePixelRatio||1,2);
  var $=function(id){ return document.getElementById(id); };
  document.documentElement.classList.add("js");
  function memoire(cle,val){ try{ if(val===undefined) return sessionStorage.getItem(cle); sessionStorage.setItem(cle,val); }catch(e){} return null; }

  /* ---------- En-tête : menu, masquage au défilement, barre de lecture ---------- */
  var entete=$("entete"), nav=$("nav-main"), btn=$("menu-btn"), barre=$("lecture"), yPrec=scrollY;
  function fermeMenu(){ nav.classList.remove("open"); btn.setAttribute("aria-expanded","false"); document.body.classList.remove("menu-ouvert"); }
  function etat(){
    var y=scrollY, ouvert=nav.classList.contains("open");
    entete.classList.toggle("plein", y>40||ouvert);
    if(!ouvert && !calme) entete.classList.toggle("cache", y>yPrec+2 && y>360);
    if(y<yPrec-2 || y<360) entete.classList.remove("cache");
    yPrec=y;
    var max=document.documentElement.scrollHeight-innerHeight;
    if(barre) barre.style.transform="scaleX("+(max>0?Math.min(1,y/max):0)+")";
  }
  btn.addEventListener("click", function(){ var o=nav.classList.toggle("open"); btn.setAttribute("aria-expanded",o?"true":"false"); document.body.classList.toggle("menu-ouvert",o); entete.classList.remove("cache"); etat(); });
  nav.addEventListener("click", function(e){ if(e.target.closest("a")) fermeMenu(); });
  addEventListener("keydown", function(e){ if(e.key==="Escape" && nav.classList.contains("open")){ fermeMenu(); btn.focus(); etat(); } });
  entete.addEventListener("focusin", function(){ entete.classList.remove("cache"); });

  /* ---------- Retour en haut (emblème DuSol) ---------- */
  var haut=$("haut");
  if(haut){
    haut.addEventListener("click", function(){ scrollTo({top:0,behavior:calme?"auto":"smooth"}); var m=$("contenu"); if(m) m.focus({preventScroll:true}); });
  }

  /* ---------- Diaporama du héros ---------- */
  if($("diapo")){
    var imgs=[].slice.call(document.querySelectorAll("#diapo img")), points=$("points"), leg=$("leg"), cur=0, minuterie;
    imgs.forEach(function(im,i){ var b=document.createElement("button"); b.type="button"; b.setAttribute("aria-label","Photo "+(i+1)+" : "+im.dataset.legende); if(i===0) b.className="vue"; b.addEventListener("click",function(){ montrer(i); relancer(); }); points.appendChild(b); });
    var montrer=function(i){
      if(i===cur) return;
      // la photo qui s'efface garde son zoom jusqu'à la fin du fondu
      var sort=imgs[cur]; sort.classList.remove("vue"); sort.classList.add("part"); setTimeout(function(){ sort.classList.remove("part"); },1700);
      points.children[cur].classList.remove("vue");
      cur=i; imgs[cur].classList.remove("part"); imgs[cur].classList.add("vue"); points.children[cur].classList.add("vue"); leg.textContent=imgs[cur].dataset.legende;
    };
    var relancer=function(){ clearInterval(minuterie); if(!calme) minuterie=setInterval(function(){ var n=(cur+1)%imgs.length; if(!document.hidden && imgs[n].complete && imgs[n].naturalWidth) montrer(n); },6500); };
    relancer();
  }

  /* ---------- Jeu de semis : on sème en sillons, les plants poussent ---------- */
  var sc=document.getElementById("semis"), sx=sc.getContext("2d"), semeur=document.getElementById("semeur");
  var potager=document.getElementById("potager"), potTxt=document.getElementById("pot-txt"), potJ=document.getElementById("pot-j");
  var COL=34, RANG=58, graines=[], plants=[], occupe={}, poussiere=[], dernier=null, distance=0, total=0, souris={x:-999,y:-999}, cacheMinuterie;
  total=+(memoire("dusol-graines")||0);
  var paliers=[[10,"Première planche semée"],[25,"La parcelle prend vie"],[50,"Bravo, gardien des terres !"],[100,"Une vraie forêt nourricière"]];
  function tailleSemis(){ sc.width=innerWidth*dpr; sc.height=innerHeight*dpr; sx.setTransform(dpr,0,0,dpr,0,0); }
  function majPotager(){
    var prochain=null, prec=0;
    for(var i=0;i<paliers.length;i++){ if(total<paliers[i][0]){ prochain=paliers[i]; break; } prec=paliers[i][0]; }
    var atteint=null; paliers.forEach(function(p){ if(total===p[0]) atteint=p[1]; });
    if(atteint){ potTxt.innerHTML="<b>"+total+"</b> graines · "+atteint; potager.classList.remove("palier"); void potager.offsetWidth; potager.classList.add("palier"); }
    else if(total>0) potTxt.innerHTML="<b>"+total+"</b> graine"+(total>1?"s":"")+" semée"+(total>1?"s":"");
    potJ.style.width=prochain?((total-prec)/(prochain[0]-prec)*100)+"%":"100%";
    memoire("dusol-graines",String(total));
  }
  function semer(cx,cy){
    var py=cy+scrollY, tx=Math.round(cx/COL)*COL, ty=Math.ceil((py+20)/RANG)*RANG, cle=tx+":"+ty;
    if(occupe[cle]) return false;
    occupe[cle]=1;
    graines.push({x0:cx,y0:py,x1:tx,y1:ty,t:0,d:26+Math.random()*8,r:Math.random()*6});
    total++; majPotager(); return true;
  }
  function bouge(e){
    souris.x=e.clientX; souris.y=e.clientY;
    if(e.pointerType && e.pointerType!=="mouse") return;
    var surLien=!!e.target.closest("a,button,input,label");
    semeur.classList.toggle("on",!surLien);
    semeur.style.transform="translate("+e.clientX+"px,"+e.clientY+"px)";
    potager.classList.add("on"); clearTimeout(cacheMinuterie);
    if(surLien){ dernier=null; return; }
    if(dernier){ var dx=e.clientX-dernier.x, dy=e.clientY-dernier.y; distance+=Math.sqrt(dx*dx+dy*dy);
      if(distance>COL*.9){ distance=0; if(semer(e.clientX,e.clientY)){ semeur.classList.add("seme"); setTimeout(function(){semeur.classList.remove("seme");},140); } } }
    dernier={x:e.clientX,y:e.clientY};
  }
  if(!calme){
    [].slice.call(document.querySelectorAll(".semer")).forEach(function(z){
      z.addEventListener("pointermove", bouge);
      z.addEventListener("pointerleave", function(){ semeur.classList.remove("on"); dernier=null; souris.x=-999; cacheMinuterie=setTimeout(function(){ potager.classList.remove("on"); },1800); });
      z.addEventListener("pointerdown", function(e){
        if(e.target.closest("a,button,input,label")) return;
        potager.classList.add("on"); clearTimeout(cacheMinuterie);
        for(var k=-2;k<=2;k++) semer(e.clientX+k*COL, e.clientY);
        if(e.pointerType!=="mouse") cacheMinuterie=setTimeout(function(){ potager.classList.remove("on"); },2500);
      });
    });
  }
  function ease(k){ return 1-Math.pow(1-k,3); }
  function rebond(k){ var c=1.7; return 1+(c+1)*Math.pow(k-1,3)+c*Math.pow(k-1,2); }
  function clamp01(v){ return v<0?0:v>1?1:v; }
  function feuille(lg,lar,c1,c2){
    var g=sx.createLinearGradient(0,0,lg,0); g.addColorStop(0,c1); g.addColorStop(1,c2);
    sx.fillStyle=g; sx.beginPath(); sx.moveTo(0,0); sx.bezierCurveTo(lg*.3,-lar,lg*.75,-lar*.9,lg,0); sx.bezierCurveTo(lg*.75,lar*.55,lg*.3,lar*.6,0,0); sx.fill();
    sx.strokeStyle="rgba(28,41,22,.45)"; sx.lineWidth=.8; sx.beginPath(); sx.moveTo(1,0); sx.quadraticCurveTo(lg*.5,-lar*.12,lg*.92,0); sx.stroke();
  }
  function dessinePlant(p,now){
    var a=(now-p.ne)/1000, y=p.y-scrollY, x=p.x;
    if(y<-80||y>innerHeight+30) return;
    var fin=p.vie, alpha=a>fin-1.2?clamp01((fin-a)/1.2):1;
    sx.globalAlpha=alpha;
    var dxs=souris.x-x, dys=souris.y-(y-p.h*.6), proche=dxs*dxs+dys*dys<900;
    if(proche) p.agite=1; p.agite*=Math.pow(.96,pas);
    var vent=Math.sin(now/700+x*.05)*1.6+Math.sin(now/90)*p.agite*5;
    // butte de terre
    var b=ease(clamp01(a/.25));
    sx.fillStyle="#3A2A16"; sx.beginPath(); sx.ellipse(x,y+1,9*b,3.4*b,0,0,6.283); sx.fill();
    sx.fillStyle="#6B4C2A"; sx.beginPath(); sx.ellipse(x,y,7*b,2.2*b,0,Math.PI,6.283); sx.fill();
    // tige
    var t=ease(clamp01((a-.15)/.9)), h=p.h*t; if(t<=0){ sx.globalAlpha=1; return; }
    var tx=x+vent*t, ty=y-h;
    sx.strokeStyle="#6E9A55"; sx.lineWidth=2.4; sx.lineCap="round";
    sx.beginPath(); sx.moveTo(x,y); sx.quadraticCurveTo(x+p.s*3+vent*.4,y-h*.55,tx,ty); sx.stroke();
    // cotylédons
    var c=rebond(clamp01((a-.5)/.5)); if(c>0){ var cy=y-h*.45, cx=x+vent*.45;
      sx.save(); sx.translate(cx,cy); sx.rotate(-2.5+vent*.02); sx.scale(c,c); feuille(9,4.5,"#8DB27C","#B9D49B"); sx.restore();
      sx.save(); sx.translate(cx,cy); sx.rotate(-.64+vent*.02); sx.scale(c,c); feuille(9,4.5,"#8DB27C","#B9D49B"); sx.restore(); }
    // vraies feuilles
    var f=rebond(clamp01((a-.95)/.6)); if(f>0){
      sx.save(); sx.translate(tx,ty); sx.rotate(-2.25+vent*.03); sx.scale(f,f); feuille(15,7,"#436336","#7FA66A"); sx.restore();
      sx.save(); sx.translate(tx,ty); sx.rotate(-.9+vent*.03); sx.scale(f,f); feuille(15,7,"#436336","#7FA66A"); sx.restore(); }
    // bouton doré pour certains plants
    if(p.fleur){ var o=rebond(clamp01((a-1.6)/.5)); if(o>0){ sx.save(); sx.translate(tx,ty-2); sx.scale(o,o); var gr=sx.createRadialGradient(-1,-1,0,0,0,5); gr.addColorStop(0,"#F6DA9C"); gr.addColorStop(1,"#C98E36"); sx.fillStyle=gr; sx.beginPath(); sx.arc(0,0,4.2,0,6.283); sx.fill(); sx.restore(); } }
    sx.globalAlpha=1;
  }
  var pas=1, semisVide=false;
  function dessineSemis(now){
    var vide=!graines.length&&!plants.length&&!poussiere.length;
    if(vide&&semisVide) return;
    semisVide=vide;
    sx.clearRect(0,0,innerWidth,innerHeight);
    for(var i=graines.length-1;i>=0;i--){
      var g=graines[i]; g.t+=pas; var k=Math.min(1,g.t/g.d), e=ease(k);
      var gx=g.x0+(g.x1-g.x0)*e, gy=g.y0+(g.y1-g.y0)*k*k - Math.sin(k*Math.PI)*28 - scrollY;
      if(k>=1){ plants.push({x:g.x1,y:g.y1,ne:now,h:20+Math.random()*12,s:Math.random()<.5?-1:1,fleur:Math.random()<.22,vie:9+Math.random()*3,agite:0});
        for(var q=0;q<6;q++) poussiere.push({x:g.x1,y:g.y1,vx:(Math.random()-.5)*2.4,vy:-Math.random()*2.2,v:1});
        graines.splice(i,1); continue; }
      sx.save(); sx.translate(gx,gy); sx.rotate(g.r+k*6);
      var gg=sx.createRadialGradient(-1,-1,0,0,0,5); gg.addColorStop(0,"#F3CF8A"); gg.addColorStop(1,"#9A6A2C");
      sx.fillStyle=gg; sx.beginPath(); sx.ellipse(0,0,3,4.3,0,0,6.283); sx.fill(); sx.restore();
    }
    for(var d=poussiere.length-1;d>=0;d--){ var u=poussiere[d]; u.vy+=.15*pas; u.x+=u.vx*pas; u.y+=u.vy*pas; u.v-=.035*pas; if(u.v<=0){ poussiere.splice(d,1); continue; }
      sx.fillStyle="rgba(120,86,52,"+u.v.toFixed(2)+")"; sx.beginPath(); sx.arc(u.x,u.y-scrollY,1.6,0,6.283); sx.fill(); }
    for(var j=plants.length-1;j>=0;j--){ var p=plants[j]; if((now-p.ne)/1000>p.vie){ delete occupe[p.x+":"+p.y]; plants.splice(j,1); continue; } dessinePlant(p,now); }
    if(plants.length>160){ var vieux=plants.shift(); delete occupe[vieux.x+":"+vieux.y]; }
  }
  if(total>0) majPotager();


  /* ---------- Vidéo ---------- */
  var vs=$("video-sols"), lire=$("lire");
  if(vs&&lire){
    lire.addEventListener("click", function(){ vs.controls=true; lire.hidden=true; var p=vs.play(); if(p&&p.catch) p.catch(function(){ vs.muted=true; vs.play().catch(function(){}); }); });
    vs.addEventListener("ended", function(){ vs.controls=false; lire.hidden=false; });
  }

  /* ---------- Sceau : l'emblème tourne avec la lecture ---------- */
  var sceau=document.querySelector(".sceau .anneau-texte");
  function tourneSceau(){ if(!sceau||calme) return; var r=sceau.getBoundingClientRect(); if(r.bottom<0||r.top>innerHeight) return; sceau.style.transform="rotate("+((r.top+r.height/2-innerHeight/2)*-.18)+"deg)"; }

  /* ---------- Racines qui poussent avec la lecture ---------- */
  var rc=$("racines"), rx=rc&&rc.getContext("2d"), qui=rc&&rc.parentNode, segs=[], RW=0, RH=0, visQui=false, avance=0, but=0;
  function genRacines(){
    if(!rc||(RW===qui.clientWidth&&RH===qui.clientHeight)) return;
    RW=qui.clientWidth; RH=qui.clientHeight; rc.width=RW*dpr; rc.height=RH*dpr; rx.setTransform(dpr,0,0,dpr,0,0);
    segs=[]; var s=7; function rnd(){ s=(s*9301+49297)%233280; return s/233280; }
    function pousse(x,y,a,l,ep,p){ var n=Math.max(3,Math.round(l/14)),px=x,py=y; for(var i=0;i<n;i++){ a+=(rnd()-.5)*.5; a=a*.9+Math.PI/2*.1; var nx=px+Math.cos(a)*14, ny=py+Math.sin(a)*14; segs.push({x1:px,y1:py,x2:nx,y2:ny,ep:ep*(1-i/n*.6),d:py/RH}); px=nx; py=ny; if(p<3&&rnd()<.12) pousse(px,py,a+(rnd()<.5?-1:1)*(.5+rnd()*.6),l*(.4+rnd()*.35),ep*.6,p+1); } }
    (RW<700?[.08,.92]:[.04,.96]).forEach(function(c){ pousse(RW*c,0,Math.PI/2,RH*.95,3,0); });
    segs.sort(function(a,b){ return a.d-b.d; });
  }
  function viseRacines(){
    if(!rc) return;
    var r=qui.getBoundingClientRect(); but=calme?1:Math.max(0,Math.min(1,(innerHeight-r.top)/(r.height+innerHeight*.3)));
    if(calme){ avance=1; dessineRacines(); }
  }
  // Les racines rattrapent la lecture en douceur, et leur pointe s'affine
  function pousseRacines(){ if(Math.abs(but-avance)<.0004) return; avance+=(but-avance)*(1-Math.pow(.9,pas)); dessineRacines(); }
  function dessineRacines(){
    if(!rc) return;
    var front=avance*1.15;
    rx.clearRect(0,0,RW,RH); rx.lineCap="round"; rx.strokeStyle="rgba(223,168,81,.6)";
    for(var i=0;i<segs.length;i++){ var g=segs[i]; if(g.d>front) break; rx.lineWidth=g.ep*(calme?1:Math.min(1,.15+(front-g.d)/.06)); rx.beginPath(); rx.moveTo(g.x1,g.y1); rx.lineTo(g.x2,g.y2); rx.stroke(); }
  }

  /* ---------- Pluie fine ---------- */
  var plc=$("pluie"), plx=plc&&plc.getContext("2d"), plz=plc&&plc.parentNode, gouttes=[], LW=0, LH=0, visPluie=false;
  function initPluie(){ if(!plc||(LW===plz.clientWidth&&LH===plz.clientHeight)) return; LW=plz.clientWidth; LH=plz.clientHeight; plc.width=LW*dpr; plc.height=LH*dpr; plx.setTransform(dpr,0,0,dpr,0,0); gouttes=[]; for(var i=0;i<70;i++) gouttes.push({x:Math.random()*LW,y:Math.random()*LH,v:1.2+Math.random()*2.4,l:8+Math.random()*16}); }
  function dessinePluie(){ plx.clearRect(0,0,LW,LH); plx.strokeStyle="rgba(223,168,81,.15)"; plx.lineWidth=1.2; for(var i=0;i<gouttes.length;i++){ var g=gouttes[i]; g.y+=g.v*pas; if(g.y>LH){ g.y=-20; g.x=Math.random()*LW; } plx.globalAlpha=Math.max(0,1-g.y/LH); plx.beginPath(); plx.moveTo(g.x,g.y); plx.lineTo(g.x,g.y+g.l); plx.stroke(); } plx.globalAlpha=1; }

  /* ---------- Parallaxe ---------- */
  var para=[].slice.call(document.querySelectorAll("[data-para]")), fondHero=document.querySelector(".hero-page .fond img");
  function parallaxe(){
    if(calme) return;
    para.forEach(function(im){ var r=im.parentNode.getBoundingClientRect(); if(r.bottom<0||r.top>innerHeight) return; var c=(r.top+r.height/2-innerHeight/2)/innerHeight; im.style.transform="translateY("+(-8+c*-10)+"%)"; });
    if(fondHero && scrollY<innerHeight) fondHero.style.translate="0 "+(scrollY*.28)+"px";
  }

  if("IntersectionObserver" in window){
    if(plc) new IntersectionObserver(function(e){ visPluie=e[0].isIntersecting; }).observe(plz);
    if(rc) new IntersectionObserver(function(e){ visQui=e[0].isIntersecting; if(visQui) viseRacines(); }).observe(qui);
  }
  var nbBoucle=[];
  var tPrec=0;
  function boucle(now){ now=now||performance.now(); pas=tPrec?Math.min(3,(now-tPrec)/16.667):1; tPrec=now;
    if(!calme){ dessineSemis(now); if(visPluie) dessinePluie(); if(visQui) pousseRacines(); } nbBoucle.forEach(function(f){ f(now); }); requestAnimationFrame(boucle); }
  function auDefil(){ etat(); if(visQui||calme) viseRacines(); parallaxe(); tourneSceau(); if(haut) haut.classList.toggle("on", scrollY>innerHeight*.9); }
  addEventListener("scroll", auDefil, {passive:true});
  var mt; addEventListener("resize", function(){ clearTimeout(mt); mt=setTimeout(function(){ tailleSemis(); genRacines(); initPluie(); dessineRacines(); auDefil(); },150); });
  tailleSemis(); genRacines(); initPluie(); auDefil(); viseRacines(); requestAnimationFrame(boucle);
  if(rc && "ResizeObserver" in window) new ResizeObserver(function(){ genRacines(); dessineRacines(); }).observe(qui);

  /* ---------- Apparitions et compteurs ---------- */
  var cibles=[].slice.call(document.querySelectorAll(".monte-in"));
  function compter(el){ var fin=+el.dataset.compte, dep=+(el.dataset.depart||0), t0=null; function pas(t){ if(!t0) t0=t; var k=Math.min(1,(t-t0)/1400), e=1-Math.pow(1-k,3); el.textContent=Math.round(dep+(fin-dep)*e); if(k<1) requestAnimationFrame(pas); } requestAnimationFrame(pas); }
  // Une fois l'élément apparu, on retire les classes : ses propres effets au survol reprennent la main
  function reveler(el,retard){
    if(el.classList.contains("vu")) return;
    el.style.transitionDelay=retard+"ms"; el.classList.add("vu");
    setTimeout(function(){ el.classList.remove("monte-in","vu"); el.style.transitionDelay=""; },retard+950);
  }
  if("IntersectionObserver" in window && !calme){
    var io=new IntersectionObserver(function(es){ var rang=0; es.forEach(function(e){ if(e.isIntersecting){ io.unobserve(e.target); reveler(e.target,Math.min(rang++,5)*80); } }); },{rootMargin:"0px 0px -8% 0px"});
    cibles.forEach(function(el){ io.observe(el); });
    var ic=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ compter(e.target); ic.unobserve(e.target); } }); },{threshold:.6});
    document.querySelectorAll("[data-compte]").forEach(function(el){ el.textContent=el.dataset.depart||"0"; ic.observe(el); });
  } else cibles.forEach(function(el){ el.classList.add("vu"); });
  setTimeout(function(){ cibles.forEach(function(el){ if(el.classList.contains("monte-in") && el.getBoundingClientRect().top<innerHeight) reveler(el,0); }); },2500);

  /* ---------- Cartes des domaines : le texte s'ouvre à sa hauteur exacte ---------- */
  document.querySelectorAll(".dom").forEach(function(c){ var p=c.querySelector("p"); if(!p) return; function mesure(){ p.style.setProperty("--h",p.scrollHeight+"px"); } c.addEventListener("pointerenter",mesure); c.addEventListener("focusin",mesure); });

  /* ---------- Compte à rebours de l'événement à la une (dates dans contenu/donnees/evenement.yml) ---------- */
  var compteEl=document.querySelector(".compte[data-debut]");
  if(compteEl && $("cj")){
    var debutJms=Date.parse(compteEl.dataset.debut), finJms=Date.parse(compteEl.dataset.fin);
    var rebours=function(){
      var maintenant=Date.now();
      if(maintenant>=debutJms){
        var etat=document.createElement("p"); etat.className="etat-jms";
        etat.textContent=maintenant<finJms?compteEl.dataset.enCours:compteEl.dataset.termine;
        compteEl.replaceChildren(etat);
        clearInterval(minuteurJms); return;
      }
      var s=Math.floor((debutJms-maintenant)/1000);
      $("cj").textContent=Math.floor(s/86400); $("ch").textContent=String(Math.floor(s%86400/3600)).padStart(2,"0");
      $("cm").textContent=String(Math.floor(s%3600/60)).padStart(2,"0"); $("cs").textContent=String(s%60).padStart(2,"0");
    };
    var minuteurJms=setInterval(rebours,1000); rebours();
  }

  /* ---------- Copier ---------- */
  document.querySelectorAll("[data-copie]").forEach(function(b){ b.addEventListener("click", function(){ var el=$(b.dataset.copie); function choisir(){ var r=document.createRange(); r.selectNodeContents(el); var s=getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent="Sélectionné"; } try{ navigator.clipboard.writeText(el.textContent.trim()).then(function(){ b.textContent="Copié"; },choisir); }catch(e){ choisir(); } }); });

  /* ---------- Carte du Togo ---------- */
  var carte=$("carte-togo");
  if(carte){
    var regions=[].slice.call(carte.querySelectorAll(".reg")), boutons=[].slice.call(document.querySelectorAll(".liste-regions button"));
    var fiche={nom:$("reg-nom"),chef:$("reg-chef"),dusol:$("reg-dusol")};
    var regionVue="";
    var choisitRegion=function(id){
      if(id===regionVue) return; regionVue=id;
      regions.forEach(function(r){ r.classList.toggle("choisie", r.dataset.r===id); });
      boutons.forEach(function(b){ b.setAttribute("aria-pressed", b.dataset.r===id?"true":"false"); });
      var b=boutons.filter(function(x){ return x.dataset.r===id; })[0]; if(!b) return;
      fiche.nom.textContent=b.dataset.nom; fiche.chef.textContent=b.dataset.chef; fiche.dusol.textContent=b.dataset.dusol;
      var f=fiche.nom.parentNode; f.classList.remove("entre"); void f.offsetWidth; f.classList.add("entre");
    };
    regions.forEach(function(r){ r.addEventListener("mouseenter", function(){ choisitRegion(r.dataset.r); }); r.addEventListener("click", function(){ choisitRegion(r.dataset.r); }); });
    boutons.forEach(function(b){ b.addEventListener("click", function(){ choisitRegion(b.dataset.r); }); b.addEventListener("mouseenter", function(){ choisitRegion(b.dataset.r); }); });
    if("IntersectionObserver" in window){ var ioc=new IntersectionObserver(function(es){ if(es[0].isIntersecting){ carte.classList.add("pousse"); setTimeout(function(){ carte.classList.add("prete"); },1300); ioc.disconnect(); } },{threshold:.3}); ioc.observe(carte); } else carte.classList.add("pousse");
    choisitRegion("maritime");
  }

  /* ---------- Formulaire de contact : prépare un courriel ---------- */
  var fc=$("form-contact");
  if(fc){
    var objet=$("fc-objet"), param=new URLSearchParams(location.search).get("objet");
    if(param && objet.querySelector('option[value="'+param+'"]')) objet.value=param;
    fc.addEventListener("submit", function(e){
      e.preventDefault();
      var nom=$("fc-nom").value.trim(), msg=$("fc-message").value.trim(), err=$("fc-erreur");
      if(!nom||!msg){ err.hidden=false; (nom?$("fc-message"):$("fc-nom")).focus(); return; }
      err.hidden=true;
      var sujet=objet.options[objet.selectedIndex].text+" · "+nom;
      var corps=msg+"\n\n"+nom+($("fc-org").value.trim()?"\n"+$("fc-org").value.trim():"");
      location.href="mailto:"+(fc.dataset.courriel||"dusoltogo@gmail.com")+"?subject="+encodeURIComponent(sujet)+"&body="+encodeURIComponent(corps);
      $("fc-ok").hidden=false;
    });
  }

  /* ---------- Objectifs de développement durable ---------- */
  if($("odd-detail")) (function(){
    var det=$("odd-detail"), tuiles=[].slice.call(document.querySelectorAll(".odd-tuile")), barreOdd=$("odd-p"), i0=0, auto=!calme, t0=performance.now(), vis=false, pause=false, DUREE=6500;
    function montre(i,focus){
      i0=i; var t=tuiles[i];
      tuiles.forEach(function(x,k){ x.setAttribute("aria-selected", k===i?"true":"false"); x.tabIndex=k===i?0:-1; });
      det.style.setProperty("--c",t.dataset.c); det.setAttribute("aria-labelledby",t.id);
      $("odd-gros").textContent=t.dataset.n; $("odd-n").textContent=t.dataset.n;
      $("odd-titre").textContent=t.dataset.titre; $("odd-txt").textContent=t.dataset.texte;
      det.querySelectorAll(".haut,.bas").forEach(function(el){ el.classList.remove("entre"); void el.offsetWidth; el.classList.add("entre"); });
      if(focus) t.focus();
      t0=performance.now();
    }
    function arrete(){ auto=false; barreOdd.style.transform="scaleX(0)"; }
    // Même hauteur pour les neuf objectifs : le bas de la page ne bouge plus à chaque changement
    function cale(){
      var h=0, haut=$("odd-titre").textContent, bas=$("odd-txt").textContent; det.style.minHeight="";
      tuiles.forEach(function(t){ $("odd-titre").textContent=t.dataset.titre; $("odd-txt").textContent=t.dataset.texte; h=Math.max(h,det.offsetHeight); });
      $("odd-titre").textContent=haut; $("odd-txt").textContent=bas; det.style.minHeight=h+"px";
    }
    var largeurOdd=0, mo; function siLargeur(){ if(det.clientWidth!==largeurOdd){ cale(); largeurOdd=det.clientWidth; } }
    siLargeur(); if(document.fonts&&document.fonts.ready) document.fonts.ready.then(function(){ largeurOdd=0; siLargeur(); });
    addEventListener("resize", function(){ clearTimeout(mo); mo=setTimeout(siLargeur,150); });
    tuiles.forEach(function(t,k){ t.addEventListener("click", function(){ arrete(); montre(k); }); });
    document.querySelector(".odd-tuiles").addEventListener("keydown", function(e){
      var d=e.key==="ArrowRight"||e.key==="ArrowDown"?1:e.key==="ArrowLeft"||e.key==="ArrowUp"?-1:0;
      if(e.key==="Home"){ e.preventDefault(); arrete(); montre(0,true); return; }
      if(e.key==="End"){ e.preventDefault(); arrete(); montre(tuiles.length-1,true); return; }
      if(!d) return; e.preventDefault(); arrete(); montre((i0+d+tuiles.length)%tuiles.length,true); });
    var ecoule=0;
    det.addEventListener("pointerenter", function(e){ if(e.pointerType==="mouse"){ pause=true; ecoule=performance.now()-t0; } });
    det.addEventListener("pointerleave", function(){ if(pause){ pause=false; t0=performance.now()-ecoule; } });
    if("IntersectionObserver" in window) new IntersectionObserver(function(es){ vis=es[0].isIntersecting; if(vis) t0=performance.now(); },{threshold:.35}).observe(det);
    nbBoucle.push(function(now){ if(auto&&vis&&!pause&&!document.hidden){ var e=Math.max(0,(now-t0)/DUREE); barreOdd.style.transform="scaleX("+Math.min(1,e)+")"; if(e>=1) montre((i0+1)%tuiles.length); } });
  })();

  /* ---------- Faire un don : la parcelle ---------- */
  if($("parcelle")) (function(){
  var fmt=function(n){ return Math.round(n).toLocaleString("fr-FR").replace(/[  ]/g," "); };
  // Équivalences indicatives (coût d'une unité en FCFA) : à valider par l'équipe DuSol.
  var CAUSES={
    pepiniere:{cout:500,  lab:function(q){ return q+(q>1?" plants":" plant"); },          u:function(q){ return q>1?"plants de pépinière":"plant de pépinière"; },
               frac:"d'un plant", phr:function(q){ return "vous faites pousser <strong>"+q+"</strong> dans une pépinière communautaire, prêts à être replantés."; }},
    restaurer:{cout:1000, lab:function(q){ return q+" m²"; },                                u:function(){ return "m² de terre restaurée"; },
               frac:"d'un m²", phr:function(q){ return "vous aidez à restaurer <strong>"+q+"</strong> de terre dégradée, avec du compost, du paillage et une couverture végétale."; }},
    former:   {cout:5000, lab:function(q){ return q+(q>1?" journées":" journée"); },      u:function(q){ return q>1?"journées de formation":"journée de formation"; },
               frac:"d'une journée de formation", phr:function(q){ return "vous offrez <strong>"+q+"</strong> de formation pratique à de jeunes ambassadeurs du sol."; }},
    equiper:  {cout:10000,lab:function(q){ return q+(q>1?" productrices":" productrice"); }, u:function(q){ return q>1?"productrices équipées":"productrice équipée"; },
               frac:"d'un kit de semences", phr:function(q){ return "vous équipez <strong>"+q+"</strong> d'un kit de semences et de petits outils."; }}
  };
  var NIVEAUX=[[0,"Graine"],[5000,"Pousse"],[25000,"Arbre"],[50000,"Forêt"]];
  var cause="pepiniere", montant=10000, mensuel=false, niveauActuel=-1;
  var rng=document.getElementById("don-range"), saisie=document.getElementById("don-saisie"), btnDon=document.getElementById("btn-don");
  var impN=document.getElementById("imp-n"), impU=document.getElementById("imp-u"), impPlus=document.getElementById("imp-plus"), impPhrase=document.getElementById("imp-phrase");
  var montantsBtns=[].slice.call(document.querySelectorAll("#montants button")), causesBtns=[].slice.call(document.querySelectorAll(".cause"));

  // Le curseur suit une échelle logarithmique : plus fin pour les petits montants.
  function posVersMontant(p){ var m=1000*Math.pow(100,p/1000); var pas=m<10000?500:m<50000?1000:5000; return Math.max(1000,Math.round(m/pas)*pas); }
  function montantVersPos(m){ return Math.max(0,Math.min(1000,1000*Math.log(Math.max(m,1000)/1000)/Math.log(100))); }

  function majDon(source){
    var c=CAUSES[cause], n=montant/c.cout, q=Math.floor(n);
    if(source!=="saisie") saisie.value=fmt(montant);
    if(source!=="range") rng.value=montantVersPos(montant);
    rng.style.setProperty("--p",(rng.value/10)+"%");
    montantsBtns.forEach(function(b){ b.setAttribute("aria-pressed", +b.dataset.m===montant?"true":"false"); });
    btnDon.textContent="Faire un don de "+fmt(montant)+" FCFA"+(mensuel?" par mois":"");
    var debut="Avec "+fmt(montant)+" FCFA"+(mensuel?" par mois":"")+", ", txt;
    if(q>=1){ txt=debut+c.phr(c.lab(q)); cible.n=q; cible.pct=false; impU.textContent=c.u(q); }
    else { var pct=Math.max(1,Math.round(n*100)); txt=debut+"vous financez <strong>"+pct+" %</strong> "+c.frac+"."; cible.n=pct; cible.pct=true; impU.textContent=c.frac; }
    if(mensuel){ var an=Math.floor(n*12); if(an>=1) txt+=" Sur un an, cela représente <strong>"+c.lab(an)+"</strong>."; }
    impPhrase.innerHTML=txt;
    var surplus=q-CELL.length; impPlus.hidden=surplus<=0; if(surplus>0) impPlus.textContent="+ "+fmt(surplus)+" au-delà de la parcelle";
    var niv=0, annuel=montant*(mensuel?12:1); NIVEAUX.forEach(function(v,i){ if(annuel>=v[0]) niv=i; });
    document.getElementById("niv-nom").textContent=NIVEAUX[niv][1];
    document.querySelectorAll("#niv li").forEach(function(li,i){ li.classList.toggle("on",i<=niv); });
    if(niveauActuel>=0&&niv>niveauActuel){ var nb=document.querySelector(".niveau"); nb.classList.remove("monte"); void nb.offsetWidth; nb.classList.add("monte"); }
    niveauActuel=niv;
    poseCibles(n);
    document.getElementById("merci").hidden=true; floraison=0;
  }

  /* Dessin de la parcelle */
  var pc=document.getElementById("parcelle"), px=pc.getContext("2d"), PW=0, PH=0, RANGS=4, COLS=10, CELL=[], cible={n:0,pct:false}, affiche=0, floraison=0, parcVis=false;
  var s0=11; function alea(){ s0=(s0*9301+49297)%233280; return s0/233280; }
  for(var i=0;i<RANGS*COLS;i++) CELL.push({v:0,de:0,but:0,t0:0,sd:alea(),jx:(alea()-.5)*.28,jy:(alea()-.5)*.25});
  // Ordre de remplissage : rang de devant d'abord, du centre vers les bords.
  var ORDRE=[]; for(var r=RANGS-1;r>=0;r--){ var cs=[]; for(var c=0;c<COLS;c++) cs.push(c); cs.sort(function(a,b){ return Math.abs(a-(COLS-1)/2)-Math.abs(b-(COLS-1)/2)||a-b; }); cs.forEach(function(c){ ORDRE.push(r*COLS+c); }); }
  var nPrec=0;
  function poseCibles(n, depuisZero){
    var t=performance.now(), base=depuisZero?0:nPrec;
    ORDRE.forEach(function(idx,k){
      var cel=CELL[idx], but=Math.max(0,Math.min(1,n-k));
      if(depuisZero){ cel.v=0; }
      if(but!==cel.but||depuisZero){
        cel.de=cel.v; cel.but=but;
        cel.t0=t+(but>cel.v ? Math.max(0,k-Math.floor(base))*38 : Math.max(0,Math.ceil(base)-1-k)*16);
      }
    });
    nPrec=n;
  }
  function tailleParcelle(){ var r=pc.getBoundingClientRect(); PW=r.width; PH=r.height; pc.width=Math.round(PW*dpr); pc.height=Math.round(PH*dpr); px.setTransform(dpr,0,0,dpr,0,0); }
  function ease(x){ return 1-Math.pow(1-x,3); }
  function rebond(x){ var c1=1.70158,c3=c1+1; return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2); }
  function cl(x){ return x<0?0:x>1?1:x; }
  function geo(idx){
    var r=Math.floor(idx/COLS), c=idx%COLS, f=(r+.5)/RANGS, cel=CELL[idx];
    var hz=PH*.36, bas=PH*.83, y=hz+(bas-hz)*(.1+.86*f);
    var lb=PW*.66, lf=PW*1.02, l=lb+(lf-lb)*f;
    var pas=l/COLS, s=.58+.42*f;
    return {x:PW/2-l/2+pas*(c+.5+cel.jx), y:y+cel.jy*pas*.18, u:Math.min(pas*.92,PH*.2)*s, s:s};
  }
  function feuille(x,y,ang,len,clair){
    if(len<=.5) return;
    px.save(); px.translate(x,y); px.rotate(ang);
    var g=px.createLinearGradient(0,0,len,0); g.addColorStop(0,"#436336"); g.addColorStop(1,clair||"#8DB872");
    px.fillStyle=g; px.beginPath(); px.moveTo(0,0);
    px.bezierCurveTo(len*.3,-len*.42,len*.75,-len*.34,len,0); px.bezierCurveTo(len*.7,len*.3,len*.3,len*.3,0,0); px.fill();
    px.strokeStyle="rgba(28,41,22,.45)"; px.lineWidth=Math.max(.6,len*.04); px.beginPath(); px.moveTo(0,0); px.lineTo(len*.85,0); px.stroke();
    px.restore();
  }
  function tige(x,y,h,sw,ep){ px.strokeStyle="#5E8A47"; px.lineWidth=ep; px.lineCap="round"; px.beginPath(); px.moveTo(x,y); px.quadraticCurveTo(x+sw*.4,y-h*.55,x+sw,y-h); px.stroke(); }
  function pousse(x,y,u,g,sd,t){
    if(g<=0) return;
    var sw=Math.sin(t/950+sd*7)*u*.07*g, h=u*(.3+.55*g)*(.85+sd*.3), tx=x+sw, ty=y-h;
    tige(x,y,h,sw,Math.max(1.2,u*.055));
    var k=rebond(cl(g*1.25)), L=u*.36*k;
    feuille(tx,ty,-.5-Math.PI/2+sw*.02,L*.9); feuille(tx,ty,.5-Math.PI/2+sw*.02,L*.9);
    if(g>.55){ var g2=rebond(cl((g-.55)/.45)); feuille(x+sw*.5,y-h*.5,-2.6,u*.3*g2,"#7FA66A"); feuille(x+sw*.5,y-h*.55,-.55,u*.3*g2,"#7FA66A"); }
    return {x:tx,y:ty-L*.3};
  }
  function trou(x,y,u){ px.fillStyle="rgba(23,17,10,.4)"; px.beginPath(); px.ellipse(x,y,u*.13,u*.045,0,0,7); px.fill(); }
  function ombre(x,y,u,k){ px.fillStyle="rgba(23,17,10,"+(.3*k)+")"; px.beginPath(); px.ellipse(x,y,u*.3,u*.07,0,0,7); px.fill(); }

  var DESSIN={
    pepiniere:function(x,y,u,v,sd,t){
      var a=rebond(cl(v*2.2)); if(a<=0){ trou(x,y,u); return; }
      ombre(x,y+u*.02,u,a);
      px.save(); px.translate(x,y); px.scale(a,a);
      px.fillStyle="#1A130A"; px.beginPath(); px.moveTo(-u*.2,-u*.3); px.lineTo(u*.2,-u*.3); px.lineTo(u*.17,0); px.quadraticCurveTo(0,u*.05,-u*.17,0); px.closePath(); px.fill();
      px.fillStyle="#2E2214"; px.fillRect(-u*.21,-u*.33,u*.42,u*.06);
      px.fillStyle="#6B4A2A"; px.beginPath(); px.ellipse(0,-u*.31,u*.19,u*.035,0,0,7); px.fill();
      px.restore();
      return pousse(x,y-u*.31*a,u,cl((v-.25)/.75),sd,t);
    },
    restaurer:function(x,y,u,v,sd,t){
      var rx=u*.5, ry=u*.18;
      px.fillStyle="#A98C5E"; px.beginPath(); px.ellipse(x,y,rx,ry,0,0,7); px.fill();
      px.strokeStyle="rgba(84,62,34,.75)"; px.lineWidth=Math.max(.7,u*.02); px.beginPath();
      px.moveTo(x-rx*.7,y-ry*.1); px.lineTo(x-rx*.25,y+ry*.2); px.lineTo(x+rx*.1,y-ry*.25); px.lineTo(x+rx*.6,y+ry*.15);
      px.moveTo(x-rx*.25,y+ry*.2); px.lineTo(x-rx*.15,y+ry*.7); px.moveTo(x+rx*.1,y-ry*.25); px.lineTo(x+rx*.2,y-ry*.75); px.stroke();
      if(v<=0) return;
      var k=ease(cl(v*1.5));
      px.fillStyle="#3A2814"; px.beginPath(); px.ellipse(x,y,rx*k*1.02,ry*k*1.05,0,0,7); px.fill();
      px.strokeStyle="rgba(201,151,82,"+(.85*k)+")"; px.lineWidth=Math.max(.8,u*.03); px.lineCap="round"; px.beginPath();
      for(var j=0;j<7;j++){ var a=j*2.4+sd*6, rr=.25+.6*((j*.37+sd)%1); var mx=x+Math.cos(a)*rx*rr*k, my=y+Math.sin(a)*ry*rr*k; px.moveTo(mx-u*.06,my-u*.01); px.lineTo(mx+u*.06,my+u*.012); }
      px.stroke();
      var g=cl((v-.4)/.6), pos=[[-.28,.05],[.04,-.12],[.3,.06]], haut=null;
      pos.forEach(function(p,j){ var h=pousse(x+rx*p[0]*2*.5,y+ry*p[1]*2,u*.55,cl(g*1.15-j*.12),sd+j*.3,t); if(j===1) haut=h; });
      return haut;
    },
    former:function(x,y,u,v,sd,t){
      var k=rebond(cl(v*1.4)); if(k<=0){ trou(x,y,u); return; }
      var corps=["#DFA851","#F5F1E8","#7FA66A","#C9874A"][Math.floor(sd*4)], peau=["#6B4423","#8D5A34","#5A3A1E"][Math.floor(sd*7)%3];
      var bob=Math.sin(t/700+sd*9)*u*.015;
      ombre(x,y+u*.02,u,k);
      px.save(); px.translate(x,y+bob); px.scale(k,k);
      px.fillStyle=corps; px.beginPath(); px.moveTo(-u*.21,0); px.lineTo(-u*.21,-u*.28); px.quadraticCurveTo(-u*.21,-u*.48,0,-u*.48); px.quadraticCurveTo(u*.21,-u*.48,u*.21,-u*.28); px.lineTo(u*.21,0); px.closePath(); px.fill();
      px.fillStyle="rgba(23,17,10,.12)"; px.fillRect(-u*.21,-u*.12,u*.42,u*.12);
      px.fillStyle=peau; px.beginPath(); px.arc(0,-u*.62,u*.13,0,7); px.fill();
      px.restore();
      var g=cl((v-.6)/.4); if(g>0){ var yy=y+bob-u*.8*k; feuille(x,yy,-Math.PI/2-.5,u*.2*rebond(g),"#F3CF8A"); feuille(x,yy,-Math.PI/2+.5,u*.2*rebond(g),"#F3CF8A"); }
      return {x:x,y:y-u*.95};
    },
    equiper:function(x,y,u,v,sd,t){
      var k=rebond(cl(v*1.4)); if(k<=0){ trou(x,y,u); return; }
      ombre(x,y+u*.02,u,k);
      px.save(); px.translate(x,y); px.scale(k,k);
      px.fillStyle="#E6DCC7"; px.strokeStyle="#B49E74"; px.lineWidth=Math.max(.8,u*.025);
      px.beginPath(); px.moveTo(-u*.2,0); px.bezierCurveTo(-u*.3,-u*.2,-u*.22,-u*.38,-u*.1,-u*.44); px.lineTo(u*.1,-u*.44); px.bezierCurveTo(u*.22,-u*.38,u*.3,-u*.2,u*.2,0); px.quadraticCurveTo(0,u*.04,-u*.2,0); px.closePath(); px.fill(); px.stroke();
      px.fillStyle="#E6DCC7"; px.beginPath(); px.moveTo(-u*.1,-u*.44); px.lineTo(-u*.15,-u*.56); px.lineTo(u*.15,-u*.56); px.lineTo(u*.1,-u*.44); px.closePath(); px.fill(); px.stroke();
      px.fillStyle="#8A6A3C"; px.fillRect(-u*.12,-u*.47,u*.24,u*.05);
      px.fillStyle="#436336"; px.beginPath(); px.arc(0,-u*.22,u*.07,0,7); px.fill();
      px.fillStyle="#DFA851"; [[.24,-.02],[.31,.01],[.27,.04]].forEach(function(p){ px.beginPath(); px.ellipse(p[0]*u,p[1]*u,u*.03,u*.02,.4,0,7); px.fill(); });
      px.restore();
      return {x:x,y:y-u*.62*k};
    }
  };
  function decor(t){
    var W=PW,H=PH,hz=H*.36,bas=H*.83;
    var g=px.createLinearGradient(0,0,0,hz); g.addColorStop(0,"#16210F"); g.addColorStop(1,"#3A4A28"); px.fillStyle=g; px.fillRect(0,0,W,hz+2);
    var sx=W*.84, sy=hz*.92, halo=px.createRadialGradient(sx,sy,0,sx,sy,W*.3); halo.addColorStop(0,"rgba(223,168,81,.55)"); halo.addColorStop(1,"rgba(223,168,81,0)");
    px.fillStyle=halo; px.fillRect(0,0,W,hz+2);
    px.fillStyle="#DFA851"; px.beginPath(); px.arc(sx,sy,H*.07,0,7); px.fill();
    px.fillStyle="#2B3A1F"; px.beginPath(); px.moveTo(0,hz); for(var xx=0;xx<=W;xx+=W/12){ px.lineTo(xx,hz-H*.035-Math.sin(xx/W*7+1)*H*.022); } px.lineTo(W,hz); px.closePath(); px.fill();
    var sol=px.createLinearGradient(0,hz,0,bas); sol.addColorStop(0,"#5C4126"); sol.addColorStop(1,"#6E4D2B");
    px.fillStyle=sol; px.beginPath(); px.moveTo(W*.17,hz); px.lineTo(W*.83,hz); px.lineTo(W*1.02,bas); px.lineTo(-W*.02,bas); px.closePath(); px.fill();
    px.fillStyle="#24331A"; px.beginPath(); px.moveTo(0,hz); px.lineTo(W*.17,hz); px.lineTo(-W*.02,bas); px.lineTo(0,bas); px.closePath(); px.fill();
    px.beginPath(); px.moveTo(W,hz); px.lineTo(W*.83,hz); px.lineTo(W*1.02,bas); px.lineTo(W,bas); px.closePath(); px.fill();
    for(var r=0;r<RANGS;r++){ var p=geo(r*COLS), q=geo(r*COLS+COLS-1), y=p.y+p.u*.04;
      px.strokeStyle="rgba(30,20,10,.38)"; px.lineWidth=2*p.s; px.beginPath(); px.moveTo(p.x-p.u*.6,y); px.lineTo(q.x+q.u*.6,y); px.stroke();
      px.strokeStyle="rgba(150,112,70,.35)"; px.lineWidth=1.2*p.s; px.beginPath(); px.moveTo(p.x-p.u*.6,y+3*p.s); px.lineTo(q.x+q.u*.6,y+3*p.s); px.stroke(); }
    var couches=["#4C371D","#3A2915","#2A1E10","#17110A"], ep=(H-bas)/couches.length;
    couches.forEach(function(col,i){ var y0=bas+i*ep; px.fillStyle=col; px.beginPath(); px.moveTo(0,y0+3);
      for(var xx=0;xx<=W;xx+=W/16){ px.lineTo(xx,y0+Math.sin(xx/W*9+i*2)*3); } px.lineTo(W,H); px.lineTo(0,H); px.closePath(); px.fill(); });
    px.fillStyle="rgba(230,220,199,.16)"; for(var j=0;j<26;j++){ var cx=((j*137.5)%100)/100*W, cy=bas+6+((j*61)%100)/100*(H-bas-8); px.beginPath(); px.ellipse(cx,cy,2+(j%3),1.4+(j%2),0,0,7); px.fill(); }
  }
  function fleur(x,y,r,k){
    if(k<=0) return; px.save(); px.translate(x,y); px.scale(k,k); px.fillStyle="#F5F1E8";
    for(var j=0;j<5;j++){ px.beginPath(); px.ellipse(Math.cos(j*1.2566)*r*.55,Math.sin(j*1.2566)*r*.55,r*.42,r*.3,j*1.2566,0,7); px.fill(); }
    px.fillStyle="#DFA851"; px.beginPath(); px.arc(0,0,r*.32,0,7); px.fill(); px.restore();
  }
  function dessineParcelle(now){
    if(!PW) return;
    px.clearRect(0,0,PW,PH); decor(now);
    var f=CAUSES[cause], dess=DESSIN[cause];
    for(var idx=0;idx<CELL.length;idx++){
      var cel=CELL[idx], p=geo(idx), a=cl((now-cel.t0)/(cel.but>cel.de?620:280));
      cel.v=calme?cel.but:cel.de+(cel.but-cel.de)*ease(a);
      var tete=dess(p.x,p.y,p.u,cel.v,cel.sd,now);
      if(floraison&&cel.but>=1&&tete){ var kf=rebond(cl((now-floraison-ORDRE.indexOf(idx)*30)/500)); fleur(tete.x,tete.y,p.u*.14,kf); }
    }
    var d=cible.n-affiche; affiche=Math.abs(d)<.5?cible.n:affiche+d*(1-Math.pow(.82,pas));
    impN.textContent=fmt(affiche)+(cible.pct?" %":"");
  }

  causesBtns.forEach(function(b){ b.addEventListener("click", function(){
    causesBtns.forEach(function(o){ o.setAttribute("aria-checked","false"); }); b.setAttribute("aria-checked","true");
    cause=b.dataset.c; affiche=0; majDon(); poseCibles(montant/CAUSES[cause].cout,true);
  }); });
  document.querySelector(".causes").addEventListener("keydown", function(e){
    var d=e.key==="ArrowDown"||e.key==="ArrowRight"?1:e.key==="ArrowUp"||e.key==="ArrowLeft"?-1:0; if(!d) return; e.preventDefault();
    var k=causesBtns.findIndex(function(b){ return b.dataset.c===cause; }); var nb=causesBtns[(k+d+causesBtns.length)%causesBtns.length]; nb.click(); nb.focus(); });
  rng.addEventListener("input", function(){ montant=posVersMontant(+rng.value); majDon("range"); });
  saisie.addEventListener("input", function(){ var v=parseInt(saisie.value.replace(/\D/g,""),10); if(v>0){ montant=v; majDon("saisie"); } });
  saisie.addEventListener("blur", function(){ if(montant<500) montant=500; saisie.value=fmt(montant); majDon(); });
  montantsBtns.forEach(function(b){ b.addEventListener("click", function(){ montant=+b.dataset.m; majDon(); }); });
  document.getElementById("don-une").addEventListener("click", function(){ mensuel=false; this.setAttribute("aria-pressed","true"); document.getElementById("don-mois").setAttribute("aria-pressed","false"); majDon(); });
  document.getElementById("don-mois").addEventListener("click", function(){ mensuel=true; this.setAttribute("aria-pressed","true"); document.getElementById("don-une").setAttribute("aria-pressed","false"); majDon(); });
  document.getElementById("form-don").addEventListener("submit", function(e){ e.preventDefault();
    var c=CAUSES[cause], q=Math.floor(montant/c.cout), nom=document.querySelector('.cause[aria-checked="true"] b').textContent.toLowerCase();
    majDon();
    document.getElementById("merci-titre").textContent=document.getElementById("niv-nom").textContent==="Forêt"?"Merci, vous faites pousser une forêt !":"Merci pour votre générosité !";
    document.getElementById("merci-txt").textContent="Votre don de "+fmt(montant)+" FCFA"+(mensuel?" par mois":"")+" servira à "+nom+(q>=1&&cause!=="equiper"?" ("+c.lab(q)+")":"")+". Pour le finaliser, contactez l'équipe de DuSol Togo, qui vous indiquera les moyens de paiement disponibles.";
    document.getElementById("merci").hidden=false; floraison=performance.now();
  });
  new IntersectionObserver(function(es){ parcVis=es[0].isIntersecting; },{rootMargin:"100px"}).observe(pc);
  addEventListener("resize", tailleParcelle);
  tailleParcelle(); majDon(); poseCibles(montant/CAUSES[cause].cout,true);
    nbBoucle.push(function(now){ if(parcVis) dessineParcelle(now); });
  })();


  /* ===== Vidéos des réseaux : le lecteur de la plateforme ne se charge qu'au clic ===== */
  document.querySelectorAll("[data-integrer]").forEach(function(c){
    var b=c.querySelector(".jouer-v");
    if(!b) return;
    b.addEventListener("click", function(){
      var f=document.createElement("iframe");
      f.src=c.dataset.integrer; f.title=c.dataset.titre||"Vidéo";
      f.allow="autoplay; encrypted-media; picture-in-picture; fullscreen; clipboard-write";
      f.allowFullscreen=true; f.referrerPolicy="strict-origin-when-cross-origin";
      c.classList.add("actif"); var l=c.closest(".lecteur"); if(l) l.classList.add("actif");
      c.appendChild(f); f.focus();
    });
  });
  /* Une seule vidéo à la fois */
  document.addEventListener("play", function(e){
    document.querySelectorAll("video").forEach(function(v){ if(v!==e.target && !v.paused) v.pause(); });
  }, true);

  /* ===== Visionneuse de photos ===== */
  var liens=[].slice.call(document.querySelectorAll("[data-agrandir]"));
  if(liens.length){
    var dlg=document.createElement("dialog"); dlg.className="visionneuse"; dlg.setAttribute("aria-label","Photo agrandie");
    dlg.innerHTML='<span class="compteur num"></span><img alt=""><p></p><button class="fermer" type="button" aria-label="Fermer">×</button><button class="prec" type="button" aria-label="Photo précédente">‹</button><button class="suiv" type="button" aria-label="Photo suivante">›</button>';
    document.body.appendChild(dlg);
    var vImg=dlg.querySelector("img"), vTxt=dlg.querySelector("p"), vNb=dlg.querySelector(".compteur"), groupe=[], rang=0, retour=null;
    function groupeDe(a){ var g=a.closest(".galerie,.medias-ev,.article")||document.body; return liens.filter(function(x){ return g.contains(x); }); }
    function montre(i){
      rang=(i+groupe.length)%groupe.length; var a=groupe[rang];
      vImg.src=a.getAttribute("href"); vImg.alt=a.dataset.legende||""; vTxt.textContent=a.dataset.legende||"";
      vNb.textContent=groupe.length>1?(rang+1)+" / "+groupe.length:"";
      dlg.querySelector(".prec").hidden=dlg.querySelector(".suiv").hidden=groupe.length<2;
    }
    function ouvre(a){ retour=a; groupe=groupeDe(a); montre(groupe.indexOf(a)); if(dlg.showModal) dlg.showModal(); else dlg.setAttribute("open",""); document.body.classList.add("menu-ouvert"); }
    function ferme(){ if(dlg.close) dlg.close(); else dlg.removeAttribute("open"); }
    dlg.addEventListener("close", function(){ document.body.classList.remove("menu-ouvert"); if(retour) retour.focus(); });
    liens.forEach(function(a){ a.addEventListener("click", function(e){ e.preventDefault(); ouvre(a); }); });
    dlg.querySelector(".fermer").addEventListener("click", ferme);
    dlg.querySelector(".prec").addEventListener("click", function(){ montre(rang-1); });
    dlg.querySelector(".suiv").addEventListener("click", function(){ montre(rang+1); });
    dlg.addEventListener("click", function(e){ if(e.target===dlg) ferme(); });
    dlg.addEventListener("keydown", function(e){ if(e.key==="ArrowLeft") montre(rang-1); else if(e.key==="ArrowRight") montre(rang+1); });
    var x0=null; dlg.addEventListener("touchstart", function(e){ x0=e.touches[0].clientX; }, {passive:true});
    dlg.addEventListener("touchend", function(e){ if(x0===null) return; var dx=e.changedTouches[0].clientX-x0; if(Math.abs(dx)>50) montre(rang+(dx<0?1:-1)); x0=null; });
  }
})();
