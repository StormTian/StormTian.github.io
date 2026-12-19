"use strict";
const prefix=(a,b)=>{let i=0;while(i<a.length&&i<b.length&&a[i]===b[i]) i++;return i;};
const simulate=(a,b,n,eligible)=>{const common=prefix(a,b);return {common,hit:eligible?Math.floor(common/n)*n:0};};
const lookback=(old,next)=>old<=next&&old>=Math.max(1,next-19);
if(typeof module!=="undefined") module.exports={simulate,lookback};
if(typeof document!=="undefined"){
 const el=id=>document.getElementById(id);
 const parse=v=>v.trim()?.split(/\s+/).filter(Boolean)??[];
 function update(){
  const a=parse(el("old").value),b=parse(el("new").value),n=Number(el("block").value);
  const {common,hit}=simulate(a,b,n,el("eligible").checked);
  el("lab-result").textContent="理论共同前缀 "+common+" token；在该教学模型下可复用 "+hit+" token。";
  const box=el("tokens");box.replaceChildren();
  b.slice(0,120).forEach((val,i)=>{const k=document.createElement("span");k.className=i<hit?"hit":i<common?"partial":"miss";k.textContent=val;k.title="第 "+(i+1)+" 个 token";box.append(k);});
  const c=Number(el("cl").value); el("claude-result").textContent="向前检查第 "+c+" 到第 "+(c-19)+" 块，"+(lookback(15,c)?"能找到第 15 块。":"够不到第 15 块。");
 }
 ["old","new","block","eligible","cl"].forEach(id=>el(id).addEventListener("input",update));update();
}

