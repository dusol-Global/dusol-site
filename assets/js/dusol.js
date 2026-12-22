/* DuSol : comportements du site. Chaque partie ne s'active que si ses éléments sont dans la page. */
(function(){
  "use strict";
  var $=function(id){ return document.getElementById(id); };

  /* Menu sur petit écran */
  var menu=$("menu"), ouvre=$("ouvre-menu");
  function bascule(ouvert){ menu.classList.toggle("ouvert",ouvert); ouvre.setAttribute("aria-expanded",String(ouvert)); ouvre.textContent=ouvert?"Fermer":"Menu"; }
  ouvre.addEventListener("click", function(){ bascule(!menu.classList.contains("ouvert")); });
  addEventListener("keydown", function(e){ if(e.key==="Escape" && menu.classList.contains("ouvert")){ bascule(false); ouvre.focus(); } });

  /* Événement : jours restants, en cours ou terminé (dates dans contenu/donnees/evenement.yml) */
  document.querySelectorAll("[data-debut]").forEach(function(el){
    var debut=Date.parse(el.dataset.debut), fin=Date.parse(el.dataset.fin), t=Date.now();
    if(t<debut){
      var j=Math.ceil((debut-t)/864e5);
      el.textContent=j>1?"Dans "+j+" jours.":"C’est demain.";
      document.querySelectorAll("[data-avant]").forEach(function(x){ x.hidden=false; });
    } else el.textContent=t<fin?el.dataset.enCours:el.dataset.termine;
  });

  /* Copier une adresse */
  document.querySelectorAll("[data-copie]").forEach(function(b){
    b.addEventListener("click", function(){
      var el=$(b.dataset.copie);
      function choisir(){ var r=document.createRange(); r.selectNodeContents(el); var s=getSelection(); s.removeAllRanges(); s.addRange(r); }
      if(navigator.clipboard) navigator.clipboard.writeText(el.textContent.trim()).then(function(){ b.textContent="Adresse copiée"; }, choisir);
      else choisir();
    });
  });

  /* Carte du Togo */
  var carte=$("carte-togo");
  if(carte){
    var regions=carte.querySelectorAll(".reg"), boutons=[].slice.call(document.querySelectorAll(".regions button"));
    var choisit=function(id){
      regions.forEach(function(r){ r.classList.toggle("choisie", r.dataset.r===id); });
      boutons.forEach(function(b){
        var oui=b.dataset.r===id;
        b.setAttribute("aria-pressed", String(oui));
        if(oui){ $("reg-nom").textContent=b.dataset.nom; $("reg-chef").textContent=b.dataset.chef; $("reg-dusol").textContent=b.dataset.dusol; }
      });
    };
    regions.forEach(function(r){ r.addEventListener("click", function(){ choisit(r.dataset.r); }); });
    boutons.forEach(function(b){ b.addEventListener("click", function(){ choisit(b.dataset.r); }); });
    choisit("maritime");
  }

  function courriel(form,sujet,corps){
    location.href="mailto:"+form.dataset.courriel+"?subject="+encodeURIComponent(sujet)+"&body="+encodeURIComponent(corps);
  }

  /* Formulaire de contact : prépare un courriel */
  var fc=$("form-contact");
  if(fc){
    var objet=$("fc-objet"), voulu=new URLSearchParams(location.search).get("objet");
    if([].some.call(objet.options, function(o){ return o.value===voulu; })) objet.value=voulu;
    fc.addEventListener("submit", function(e){
      e.preventDefault();
      var nom=$("fc-nom").value.trim(), msg=$("fc-message").value.trim(), org=$("fc-org").value.trim();
      $("fc-erreur").hidden=!!(nom&&msg);
      if(!nom||!msg){ (nom?$("fc-message"):$("fc-nom")).focus(); return; }
      courriel(fc, objet.options[objet.selectedIndex].text+" - "+nom, msg+"\n\n"+nom+(org?"\n"+org:""));
      $("fc-ok").hidden=false;
    });
  }

  /* Promesse de don : prépare un courriel */
  var fd=$("form-don");
  if(fd){
    var libre=$("don-libre");
    libre.addEventListener("input", function(){ fd.querySelectorAll('[name="montant"]').forEach(function(r){ r.checked=false; }); });
    fd.querySelectorAll('[name="montant"]').forEach(function(r){ r.addEventListener("change", function(){ libre.value=""; }); });
    fd.addEventListener("submit", function(e){
      e.preventDefault();
      var d=new FormData(fd), m=parseInt(String(d.get("montant")||libre.value).replace(/\D/g,""),10);
      $("don-erreur").hidden=m>0;
      if(!(m>0)){ libre.focus(); return; }
      var somme=m.toLocaleString("fr-FR").replace(/\s/g," ")+" FCFA";
      courriel(fd, "Promesse de don : "+somme, "Bonjour,\n\nJe souhaite faire un don à DuSol Togo.\n\nAction soutenue : "+d.get("cause")+"\nMontant : "+somme+"\nFréquence : "+d.get("frequence")+"\n\nMerci de m'indiquer les moyens de paiement disponibles.\n\nNom :\nTéléphone :\n");
      $("don-ok").hidden=false;
    });
  }

  /* Vidéos des réseaux : le lecteur de la plateforme ne se charge qu'au clic */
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

  /* Visionneuse de photos */
  var liens=[].slice.call(document.querySelectorAll("[data-agrandir]"));
  if(liens.length){
    var dlg=document.createElement("dialog"); dlg.className="visionneuse"; dlg.setAttribute("aria-label","Photo agrandie");
    dlg.innerHTML='<span class="compteur num"></span><img alt=""><p></p><button class="fermer" type="button" aria-label="Fermer">×</button><button class="prec" type="button" aria-label="Photo précédente">‹</button><button class="suiv" type="button" aria-label="Photo suivante">›</button>';
    document.body.appendChild(dlg);
    var vImg=dlg.querySelector("img"), vTxt=dlg.querySelector("p"), vNb=dlg.querySelector(".compteur"), groupe=[], rang=0, retour=null;
    function groupeDe(a){ var g=a.closest(".galerie,.article")||document.body; return liens.filter(function(x){ return g.contains(x); }); }
    function montre(i){
      rang=(i+groupe.length)%groupe.length; var a=groupe[rang];
      vImg.src=a.getAttribute("href"); vImg.alt=a.dataset.legende||""; vTxt.textContent=a.dataset.legende||"";
      vNb.textContent=groupe.length>1?(rang+1)+" / "+groupe.length:"";
      dlg.querySelector(".prec").hidden=dlg.querySelector(".suiv").hidden=groupe.length<2;
    }
    function ouvre(a){ retour=a; groupe=groupeDe(a); montre(groupe.indexOf(a)); if(dlg.showModal) dlg.showModal(); else dlg.setAttribute("open",""); document.body.classList.add("fige"); }
    function ferme(){ if(dlg.close) dlg.close(); else dlg.removeAttribute("open"); }
    dlg.addEventListener("close", function(){ document.body.classList.remove("fige"); if(retour) retour.focus(); });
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
