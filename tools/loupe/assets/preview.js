'use strict';
const $ = id => document.getElementById(id);
const node = (tag, text, cls) => {const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
let original=$('original'), rendered=$('rendered');
let snapshot, selected='', busy=false, loading=false, mediaReady=false, refreshPending=false;
let looping=false, sentencePlayback=false, followPlayback=true;
// Playback intent survives a temporary pause for decoding or buffering.
let playing=false, playAttempt=0, scrubbing=false, pendingScrub=false;
let captionStops=[],stepAnchor,stepExpiry;
let pendingStep,stepTimer,repeatingArrow,lastStepAt=-Infinity;
const icons={
  check:'<path d="m5 12 4 4L19 6"/>',
  comment:'<path d="M6 4h12a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3h-7l-6 4v-4a3 3 0 0 1-2-3V7a3 3 0 0 1 3-3Z"/><path d="M8 9h8M8 13h5"/>',
  spinner:'<path d="M20 12a8 8 0 1 1-8-8"/>',
  play:'<path d="m9 5 11 7-11 7Z" fill="currentColor" stroke="none"/>',
  pause:'<path d="M8 5v14M16 5v14" stroke-width="4"/>',
  restart:'<path d="M4 10a8 8 0 1 1 1 7M4 4v6h6"/>',
  frameBack:'<path d="M5 5v14m14-14-9 7 9 7Z"/>',
  frameForward:'<path d="M19 5v14M5 5l9 7-9 7Z"/>',
  previous:'<path d="m15 5-7 7 7 7"/>',next:'<path d="m9 5 7 7-7 7"/>',
  fullscreen:'<path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/>',
  exitFullscreen:'<path d="M3 8h5V3m13 5h-5V3M8 21v-5H3m13 5v-5h5"/>',
  pair:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16"/>',
  stack:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 12h18"/>',
  wipe:'<path d="M12 2v20M8 5H3v14h5m8-14h5v14h-5"/>',
  search:'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
  loop:'<path d="m17 2 4 4-4 4M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4m14-1v2a3 3 0 0 1-3 3H3"/>'
};
function icon(element,name){element.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${icons[name]}</svg>`;}
for(const element of document.querySelectorAll('[data-icon]'))icon(element,element.dataset.icon);
const tooltip=node('div',undefined,'control-tooltip');tooltip.id='controlTooltip';tooltip.role='tooltip';tooltip.hidden=true;
const keyLabels={Space:'空格',ArrowUp:'↑',ArrowDown:'↓',ArrowLeft:'←',ArrowRight:'→',Escape:'Esc',Control:'Ctrl',Meta:'⌘'};
const shortcutKeys=control=>control.getAttribute('aria-keyshortcuts')?.split(' ')||[];
let tooltipTarget;
function hideTooltip(){tooltip.hidden=true;tooltipTarget?.removeAttribute('aria-describedby');tooltipTarget=undefined;}
function showTooltip(target){
  if(!target)return;
  hideTooltip();tooltipTarget=target;tooltip.textContent=target.dataset.tooltip;
  for(const key of shortcutKeys(target)){
    const label=key.split('+').map(part=>keyLabels[part]||part).join('+');
    tooltip.append(node('kbd',label));
  }
  (target.closest('dialog')||document.fullscreenElement||document.body).append(tooltip);tooltip.hidden=false;
  target.setAttribute('aria-describedby',tooltip.id);
  const rect=target.getBoundingClientRect(),box=tooltip.getBoundingClientRect();
  tooltip.style.left=Math.max(8,Math.min(document.documentElement.clientWidth-box.width-8,rect.left+(rect.width-box.width)/2))+'px';
  tooltip.style.top=(rect.top>=box.height+12?rect.top-box.height-8:rect.bottom+8)+'px';
}
document.addEventListener('pointerover',e=>{if(e.pointerType!=='touch'){const target=e.target.closest('[data-tooltip]');if(target!==tooltipTarget)showTooltip(target);}});
document.addEventListener('pointerout',e=>{if(tooltipTarget&&!tooltipTarget.contains(e.relatedTarget))hideTooltip();});
document.addEventListener('focusin',e=>showTooltip(e.target.closest('[data-tooltip]')));
document.addEventListener('focusout',hideTooltip);
document.addEventListener('pointerdown',hideTooltip);
document.addEventListener('keydown',e=>{if(e.key==='Escape')hideTooltip();});
document.addEventListener('scroll',hideTooltip,true);window.addEventListener('resize',hideTooltip);
function controlHint(id,label){const control=$(id);control.setAttribute('aria-label',label);control.dataset.tooltip=label;if(tooltipTarget===control)showTooltip(control);}
function playState(){icon($('play'),playing?'pause':'play');controlHint('play',playing?'暂停':'播放');}
function loopState(value){looping=value;$('loop').setAttribute('aria-pressed',String(value));controlHint('loop',value?'取消循环此句':'循环此句');}
function formatTime(seconds){const value=Math.max(0,Math.floor(seconds)),hours=Math.floor(value/3600),minutes=Math.floor(value/60)%60;return (hours?hours+':':'')+String(minutes).padStart(2,'0')+':'+String(value%60).padStart(2,'0');}
function webURL(value){try{const url=new URL(value);return ['https:','http:'].includes(url.protocol)?url.href:undefined;}catch{return undefined;}}
function drawVideoMetadata(next){
  const video=next.content.video||{},media=next.media.original,cards=[];
  function card(label,value,detail,url){
    if(!value)return;
    const item=node('div',undefined,'video-meta-card'),content=node('dd');
    const link=webURL(url);
    if(link){const a=node('a',value);a.href=link;a.target='_blank';a.rel='noopener noreferrer';content.append(a);}else content.append(node('span',value));
    if(detail)content.append(node('small',detail));
    item.append(node('dt',label),content);cards.push(item);
  }
  card('作者',video.channel,undefined,video.channel_url);
  card('发布日期',video.published);
  card('时长',formatTime(Math.round(media.duration)));
  card('原片画质',`${media.width} × ${media.height}`,`${Number(media.fps.toFixed(3))} fps · 平均帧率`);
  card('原视频',video.url?'观看原片 ↗':undefined,undefined,video.url);
  $('videoMetadata').replaceChildren(...cards);
  const thumbnail=webURL(video.thumbnail),cover=$('videoCoverLink');
  cover.hidden=!thumbnail;
  if(thumbnail){$('videoCover').style.aspectRatio=media.display_ratio;$('videoCover').src=thumbnail;$('videoCover').alt=`${next.title} · 原视频封面`;cover.href=webURL(video.url)||thumbnail;}else{$('videoCover').removeAttribute('src');cover.removeAttribute('href');}
  $('videoDescription').hidden=!video.description;
  $('videoDescription').querySelector('p').textContent=video.description||'';
}
function playerAvailable(available){
  mediaReady=available;
  if(!available)hideSeekPreview();
  for(const id of ['play','back','forward','seek','comment'])$(id).disabled=!available;
}
playerAvailable(false);
const labels=()=>({original:'原片',rendered:'当前版',source_text:'原文',text:'译文',...snapshot?.labels});
const selectedEvent=()=>snapshot?.timeline.find(e=>e.id===selected);
const duration=()=>Math.min(...Object.values(snapshot.media).map(media=>media.duration));
async function json(url){const r=await fetch(url,{cache:'no-store'});if(!r.ok)throw Error(`读取失败 (${r.status})`);return r.json();}
function playerStatus(message='',pending=false){$('playerStatus').textContent=message;$('playerStatus').hidden=!message;$('playerStatus').classList.toggle('loading-status',pending);}
const videos=()=>snapshot.media.rendered?[original,rendered]:[original];
const position=()=>scrubbing?+$('seek').value:pendingStep??original.currentTime;
// Keep one muted pair five seconds behind and one ahead. No transcoding or file cache.
const skipSeconds=5;
const neighbors=[[],[]];
let nextWarmup=0;
function releaseNeighbors(){
  for(const pair of neighbors){
    for(const video of pair){
      video.pause();video.removeAttribute('src');video.load();video.remove();
    }
    pair.length=0;
  }
}
function disablePredecode(){
  $('predecode').setAttribute('aria-pressed','false');
  releaseNeighbors();
  playerStatus('预解码不可用，已关闭。仍可使用方向键跳转。');
}
$('predecode').onclick=()=>{
  const enabled=$('predecode').getAttribute('aria-pressed')!=='true';
  $('predecode').setAttribute('aria-pressed',String(enabled));
  if(!enabled)releaseNeighbors();
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)releaseNeighbors();});
function warmNeighbors(now){
  if(now<nextWarmup||document.hidden||scrubbing||looping||sentencePlayback||stepTimer||now-lastStepAt<250||
     $('predecode').getAttribute('aria-pressed')!=='true')return;
  nextWarmup=now+50;
  if(videos().some(v=>v.seeking||v.readyState<HTMLMediaElement.HAVE_FUTURE_DATA))return;
  neighbors.forEach((pair,i)=>{
    const target=original.currentTime+(i?skipSeconds:-skipSeconds);
    if(target<0||target>=duration()){
      for(const v of pair)if(!v.paused)v.pause();
      return;
    }
    if(!pair.length){
      for(const source of videos()){
        const v=source.cloneNode(false);
        v.removeAttribute('id');v.hidden=v.muted=true;
        source.after(v);pair.push(v);
      }
    }
    for(const v of pair){
      if(!v.readyState||v.seeking||target>=v.duration)continue;
      const drift=target-v.currentTime,rate=original.playbackRate;
      if(original.paused){
        if(!v.paused)v.pause();
        if(Math.abs(drift)>.00001)v.currentTime=target;
      }else if(Math.abs(drift)>Math.max(1,rate)||v.ended){
        v.currentTime=target;
      }else{
        // Recover the time spent seeking without restarting the decoder at high speeds.
        const adjusted=rate+Math.max(-rate*.5,Math.min(rate*.8,drift*6));
        if(Math.abs(v.playbackRate-adjusted)>.01)v.playbackRate=adjusted;
        if(v.paused)v.play().catch(error=>{
          if(error.name!=='AbortError'&&v.isConnected&&v.hidden)disablePredecode();
        });
      }
    }
  });
}
function skip(step){
  const target=position()+step*skipSeconds;
  const index=step>0?1:0,pair=neighbors[index];
  const tolerance=playing ? 0.012 : 0.00001;
  if(!pair.length||scrubbing||stepTimer||repeatingArrow||target<=0||target>=duration()||
     pair.some(v=>v.seeking||v.ended||v.paused===playing||v.readyState<HTMLMediaElement.HAVE_FUTURE_DATA||
       Math.abs(v.currentTime-target)>tolerance)){
    seek(target,{step:true});return;
  }
  // Promote both sides together. The old pair can immediately serve the reverse jump.
  ++playAttempt;
  clearTimeout(stepExpiry);stepAnchor=undefined;followTimeline();
  const current=videos();
  current.forEach((v,i)=>{
    const next=pair[i];
    next.id=v.id;v.removeAttribute('id');
    v.hidden=v.muted=true;
    next.hidden=false;next.muted=i!==0;
    next.playbackRate=original.playbackRate;
  });
  original=pair[0];
  if(pair[1])rendered=pair[1];
  neighbors[index]=neighbors[1-index];
  neighbors[1-index]=current;
  lastStepAt=performance.now();
  updateTime();updateStepButtons();
}
function hold(){
  ++playAttempt;
  original.pause();rendered.pause();
  for(const pair of neighbors)for(const v of pair)v.pause();
  rendered.playbackRate=original.playbackRate;
}
function pause(){
  playing=sentencePlayback=false;
  hold();playState();
  if(mediaReady)updateTime();
}
function followTimeline(){
  followPlayback=true;sentencePlayback=false;
  if(looping)loopState(false);
}
function flushStep(){
  if(pendingStep===undefined)return;
  for(const video of videos())video.currentTime=pendingStep;
  pendingStep=undefined;
}
function finishSteps(){
  clearTimeout(stepTimer);stepTimer=undefined;
  repeatingArrow=undefined;
  flushStep();
  startWhenReady();
}
function cancelSteps(){
  clearTimeout(stepTimer);
  stepTimer=pendingStep=repeatingArrow=undefined;
  lastStepAt=-Infinity;
}
function seek(t,{follow=true,step=false}={}){
  if(!mediaReady)return;
  clearTimeout(stepExpiry);stepAnchor=undefined;
  if(follow)followTimeline();
  if(!original.paused||!rendered.paused)hold();
  t=Math.max(0,Math.min(t,duration()));
  if(step){
    // Count every press, keeping only the latest target behind a decoding pair.
    if(!repeatingArrow||t!==position()){
      pendingStep=t;
      if(lastStepAt===-Infinity||!videos().some(v=>v.seeking))flushStep();
    }
    const now=performance.now();
    clearTimeout(stepTimer);stepTimer=undefined;
    if(repeatingArrow||pendingStep!==undefined||now-lastStepAt<120){
      // Avoid snippets of audio between repeats. An isolated press has no delay.
      stepTimer=setTimeout(finishSteps,90);
    }
    lastStepAt=now;
  }else{
    cancelSteps();
    for(const video of videos())video.currentTime=t;
  }
  updateTime();
  // Seeking between two gaps can change the available directions without changing the caption.
  if(!selected)updateStepButtons();
}
function updateTime(){
  const time=position(),total=duration(),label=`${formatTime(time)} / ${formatTime(total)}`;
  if(!scrubbing)$('seek').value=time;
  $('seek').style.setProperty('--progress',`${total?time/total*100:0}%`);
  if($('time').textContent!==label){
    $('seek').setAttribute('aria-valuetext',label);
    $('time').textContent=label;
  }
  $('time').title=`${time.toFixed(3)} / ${total.toFixed(3)} 秒`;
  updateCaption();
}
function play(){
  if(!mediaReady||loading)return;
  if(!sentencePlayback)followPlayback=true;
  if(pendingStep===undefined&&(videos().some(video=>video.ended)||original.currentTime>=duration()))seek(0,{follow:false});
  playing=true;playState();playerStatus();
  startWhenReady();
}
function startWhenReady(){
  if(!playing||scrubbing||stepTimer||!original.paused)return;
  const pair=videos();
  if(pair.some(v=>v.seeking))return;
  // Calling play() on a video at its end would restart only that side.
  if(pair.some(v=>v.ended)||original.currentTime>=duration()){pause();return;}
  if(pair.some(v=>v.readyState<HTMLMediaElement.HAVE_FUTURE_DATA))return;
  const attempt=++playAttempt;
  Promise.all(pair.map(v=>v.play())).catch(error=>{
    if(attempt!==playAttempt)return;
    pause();playerStatus('播放失败：'+error.message);
  });
}
function alignPlayback(){
  const drift=original.currentTime-rendered.currentTime;
  if(Math.abs(drift)>.25){
    // Stop the reference clock so a slow seek cannot trigger another chase.
    hold();rendered.currentTime=original.currentTime;
    return;
  }
  const rate=original.playbackRate;
  // Leave sub-10 ms jitter alone and limit speed changes to the silent side.
  const correction=Math.abs(drift)<.01?0:Math.max(-.12,Math.min(.12,drift*3));
  const target=rate*(1+correction);
  if(Math.abs(rendered.playbackRate-target)>.01)rendered.playbackRate=target;
}
function jump(id,keepPlayback=false){
  const e=snapshot?.timeline.find(row=>row.id===id);if(!e||loading||!mediaReady)return;
  const inset=Math.min(0.5/snapshot.media.original.fps,(e.end-e.start)/2);
  if(!keepPlayback)pause();
  selected=id;
  followPlayback=playing&&!looping&&!sentencePlayback;
  seek(e.start+inset,{follow:false,step:keepPlayback});detail();drawNavigation();
  if(!keepPlayback&&looping)replay();
}
function replay(){const e=selectedEvent();if(!e||loading||!mediaReady)return;pause();followPlayback=false;seek(e.start,{follow:false});sentencePlayback=true;play();}
function buildCaptionStops(events){
  const stops=[];
  for(const cue of events){
    const last=stops.at(-1);
    // Group layers revealed together, never consecutive non-overlapping flashes.
    // Measure from the first start so a sequence of overlays cannot chain indefinitely.
    if(last&&cue.start<=last.cue.start+.18&&cue.start<last.commonEnd){
      last.lastStart=cue.start;
      last.commonEnd=Math.min(last.commonEnd,cue.end);
      last.end=Math.max(last.end,cue.end);
    }else stops.push({cue,lastStart:cue.start,commonEnd:cue.end,end:cue.end});
  }
  return stops;
}
function adjacentCaption(step){
  if(stepAnchor)return captionStops[captionStops.indexOf(stepAnchor)+step];
  const manual=(!followPlayback||looping||sentencePlayback)&&selectedEvent();
  const time=manual?manual.start:position();
  const index=captionStops.findLastIndex(stop=>stop.cue.start<=time);
  if(step>0)return captionStops[index+1];
  if(index<0)return;
  const stop=captionStops[index];
  // In a gap, Up should reach the preceding cue even if an older overlay is still visible.
  const atStop=manual?time<=stop.lastStart:time<stop.end;
  return atStop?captionStops[index-1]:stop;
}
function stepCaption(step){
  const target=adjacentCaption(step);
  if(!target||!mediaReady||loading)return;
  jump(target.cue.id,true);
  // Count every press from the requested stop, independent of decoding and playback drift.
  stepAnchor=target;
  stepExpiry=setTimeout(()=>{stepAnchor=undefined;updateStepButtons();},550);
}
function updateStepButtons(){
  $('previous').disabled=!mediaReady||!adjacentCaption(-1);
  $('next').disabled=!mediaReady||!adjacentCaption(1);
}
function rebuildOptions(events){
  stepAnchor=undefined;
  captionStops=buildCaptionStops(events);
  const options=events.map(e=>{
    const text=Array.from((e.text||e.source_text||'').replace(/\s+/g,' ').trim());
    return new Option(text.slice(0,18).join('')+(text.length>18?'…':''),e.id);
  });
  const placeholder=new Option();
  placeholder.disabled=placeholder.hidden=true;
  $('event').replaceChildren(placeholder,...options);
  drawNavigation(events);
}
function drawNavigation(events=filtered()){
  const menu=$('event'),current=selectedEvent();
  const index=events.indexOf(current);
  if(index<0)menu.options[0].text=current?`当前 · ${current.text||current.source_text}`:events.length?'选择结果':'没有匹配字幕';
  menu.selectedIndex=index+1;
  menu.disabled=!events.length||!mediaReady;
  updateStepButtons();
  $('replay').disabled=$('loop').disabled=!mediaReady||!selectedEvent();
}
function detail(){
  const e=selectedEvent(),l=labels();$('current').replaceChildren();
  if(!e){$('current').append(node('p','当前没有字幕','muted'));return;}
  const meta=node('div',undefined,'caption-meta'),badge=node('span',undefined,'caption-status');badge.id='captionStatus';badge.setAttribute('role','status');
  meta.append(node('span','当前字幕'),node('strong',e.id),node('span',`${e.start.toFixed(3)} — ${e.end.toFixed(3)} s`),badge);
  const text=node('div',undefined,'caption-text');
  for(const [label,value] of [[l.source_text,e.source_text],[l.text,e.text]]){const row=node('div',undefined,'caption-row');row.append(node('span',label,'caption-language'),node('p',value));text.append(row);}
  $('current').append(meta,text);captionStatus();
}
function captionAt(time){
  let latest;
  for(const e of snapshot.timeline){
    if(e.start>time)break;
    if(time<e.end&&(!latest||e.start>latest.start||e.id===selected))latest=e;
  }
  return latest;
}
function captionStatus(){
  const e=selectedEvent(),badge=$('captionStatus');if(!e||!badge)return;
  const time=position();
  const state=loading?'loading':time<e.start?'waiting':time>=e.end?'ended':playing&&!scrubbing?'playing':'paused';
  const text={loading:'载入中',waiting:'等待开始',ended:'本句结束',paused:'已暂停',playing:'播放中'}[state];
  if(badge.dataset.state!==state){badge.dataset.state=state;badge.textContent=text;}
}
function updateCaption(){
  if(followPlayback&&!looping&&!sentencePlayback){
    const e=captionAt(position());
    const id=e?.id||'';
    if(id!==selected){selected=id;detail();drawNavigation();}
  }
  captionStatus();
}
function filtered(){
  const query=$('search').value.trim().toLowerCase(),role=$('role').value;
  return snapshot.timeline.filter(e=>(!role||e.font_roles.includes(role))&&
    (!query||[e.id,e.text,e.source_text,...e.font_roles].join(' ').toLowerCase().includes(query)));
}
function preciseTime(seconds){const ms=Math.max(0,Math.round(seconds*1000));return `${formatTime(Math.floor(ms/1000))}.${String(ms%1000).padStart(3,'0')}`;}
function setupComments(){
  const button=$('comment'),form=$('commentForm'),input=$('commentText');
  const send=$('sendComment'),close=$('closeComment'),error=$('commentError'),notice=$('commentNotice');
  let locationData,noticeTimer;
  function positionForm(){
    if(form.hidden||document.fullscreenElement)return;
    const bottom=$('playerShell').getBoundingClientRect().bottom;
    form.style.setProperty('--room',`${innerHeight-bottom-24}px`);
  }
  window.addEventListener('resize',positionForm);
  window.addEventListener('scroll',positionForm);
  document.addEventListener('fullscreenchange',()=>{
    const entry=$('commentEntry');
    if(document.fullscreenElement===$('playerShell'))$('rate').before(entry);
    else $('event').after(entry);
    positionForm();
  });
  function closeForm(){
    if(close.disabled)return;
    form.hidden=true;
    button.setAttribute('aria-expanded','false');
    controlHint('comment','暂停并评论当前位置');
    $('playerShell').focus({preventScroll:true});
    hideTooltip();
  }
  button.onclick=()=>{
    if(!form.hidden){closeForm();return;}
    pause();hideTooltip();
    const time=position();
    locationData={revision:snapshot.revision,time,selected};
    const active=snapshot.timeline.filter(e=>e.start<=time&&time<e.end);
    const ids=active.map(e=>e.id===selected?e.id+'（选中）':e.id);
    if(!ids.length)ids.push('无同屏字幕');
    if(selected&&!active.some(e=>e.id===selected))ids.push(selected+'（选中，未显示）');
    $('commentPosition').textContent=[preciseTime(time),...ids].join(' · ');
    notice.hidden=error.hidden=true;
    send.disabled=!input.value.trim();
    button.setAttribute('aria-expanded','true');
    controlHint('comment','收起评论并保留草稿');
    form.hidden=false;
    positionForm();
    input.focus({preventScroll:true});
  };
  input.oninput=()=>send.disabled=!input.value.trim();
  form.onkeydown=e=>{
    if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)&&!e.isComposing&&!e.shiftKey&&!e.altKey){
      e.preventDefault();
      if(!e.repeat&&!send.disabled)form.requestSubmit();
    }
  };
  close.onclick=closeForm;
  form.onsubmit=async e=>{
    e.preventDefault();
    if(send.disabled)return;
    send.disabled=close.disabled=input.disabled=true;
    send.textContent='正在提交…';error.hidden=true;
    try{
      const response=await fetch('/api/comment',{
        method:'POST',headers:{'Content-Type':'application/json','X-Loupe-Comment':button.dataset.token},
        body:JSON.stringify({...locationData,text:input.value})
      });
      const result=await response.json();
      if(!response.ok){
        error.textContent=result.message||'评论提交失败';error.hidden=false;
        return;
      }
      input.value='';close.disabled=false;closeForm();
      notice.textContent=result.delivery==='dispatched'?'评论已发给 Lody 处理':
        result.delivery==='accepted'?'Lody 已接收评论':'评论已加入队列';
      notice.hidden=false;
      clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>notice.hidden=true,3000);
    }catch{
      error.textContent='未收到提交结果，请先检查目标会话再重试。';error.hidden=false;
    }finally{
      send.textContent='加入队列';close.disabled=input.disabled=false;
      send.disabled=!input.value.trim();
      if(!form.hidden)input.focus({preventScroll:true});
    }
  };
}
if(!$('comment').hidden)setupComments();
function openImage(url,description){const img=$('imageDialog').querySelector('img');img.src=url;img.alt=description;$('imageDialog').showModal();}
function proofFigure(event,frame,side){
  const l=labels(),source=side==='original',figure=node('figure',undefined,'proof-side');
  const heading=node('div',!source&&snapshot.stills?.live?'当前字幕预览':l[side],'proof-side-heading');
  if(frame?.[side]){
    const zoom=node('button',undefined,'proof-image'),img=node('img');
    zoom.type='button';zoom.setAttribute('aria-label',`放大${l[side]}画面 · ${event.id}`);
    img.src=frame[side];img.alt=`${l[side]} · ${event.id} · 取帧 ${preciseTime(frame.time)}`;img.loading='lazy';
    const ratio=snapshot.stills?.live?snapshot.media.original.display_ratio:snapshot.media[side].display_ratio;
    img.width=480;img.height=Math.round(480/ratio);img.style.aspectRatio=ratio;
    zoom.onclick=()=>openImage(img.src,img.alt);zoom.append(img);figure.append(heading,zoom);
  }else figure.append(heading,node('p','暂无对照画面','proof-unavailable'));
  const caption=node('figcaption',undefined,'proof-caption');
  caption.append(node('span',source?l.source_text:l.text,'proof-language'),node('p',source?event.source_text:event.text));
  figure.append(caption);return figure;
}
function proofCard(event,frame){
  const card=node('article',undefined,'proof'),head=node('header',undefined,'proof-header');
  const identity=node('div',undefined,'proof-identity'),title=node('h3',event.id),timing=node('div',undefined,'proof-timing');
  timing.append(node('span',`字幕 ${preciseTime(event.start)} — ${preciseTime(event.end)}`));
  if(frame)timing.append(node('span',`取帧 ${preciseTime(frame.time)}`));
  identity.append(title,timing);
  const locate=node('button','定位到字幕','proof-locate');locate.type='button';
  locate.setAttribute('aria-label',`定位到字幕 ${event.id}`);
  locate.onclick=()=>{jump(event.id);$('videoPanel').scrollIntoView({behavior:'smooth'});};
  head.append(identity,locate);
  const columns=node('div',undefined,'columns');
  columns.append(proofFigure(event,frame,'original'),proofFigure(event,frame,'rendered'));
  card.append(head,columns);
  if(frame){
    const active=snapshot.timeline.filter(e=>e.id!==event.id&&e.start<=frame.time&&frame.time<e.end);
    if(active.length){
      const overlap=node('div',undefined,'proof-overlap'),list=node('ul',undefined,'proof-active');
      overlap.append(node('h4','同屏其他字幕'));
      for(const item of active){const row=node('li');row.append(node('code',item.id),node('span',item.text));list.append(row);}
      overlap.append(list);card.append(overlap);
    }
  }
  const details=node('details',undefined,'proof-details');
  details.append(node('summary','查看样式参数'),node('pre',JSON.stringify(event.style,null,2)));
  card.append(details);return card;
}
function draw(preservePosition=false){
  const previous=Array.from($('frames').children),expanded=new Set(previous.filter(card=>card.querySelector('details')?.open).map(card=>card.dataset.eventId));
  const anchor=preservePosition?previous.find(card=>{const r=card.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight;}):null;
  const anchorTop=anchor?.getBoundingClientRect().top;
  const events=filtered();rebuildOptions(events);
  $('count').textContent=`${events.length} / ${snapshot.timeline.length}`;$('empty').hidden=!!events.length;
  const frames=new Map(snapshot.frames.map(f=>[f.id,f]));
  const cards=events.map(event=>{const card=proofCard(event,frames.get(event.id));card.dataset.eventId=event.id;if(expanded.has(event.id))card.querySelector('details').open=true;return card;});
  $('frames').replaceChildren(...cards);
  if(anchor){const replacement=cards.find(card=>card.dataset.eventId===anchor.dataset.eventId);if(replacement)window.scrollBy(0,replacement.getBoundingClientRect().top-anchorTop);}
}
function loadVideo(video,url){return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{cleanup();reject(Error('视频载入超时'));},30000);
  const cleanup=()=>{clearTimeout(timer);video.removeEventListener('loadedmetadata',ok);video.removeEventListener('error',bad);};
  const ok=()=>{cleanup();resolve();},bad=()=>{cleanup();reject(Error('视频加载失败'));};
  video.addEventListener('loadedmetadata',ok);video.addEventListener('error',bad);video.src=url;video.load();
});}
async function apply(next){
  const reload=!snapshot||!mediaReady||['original','rendered'].some(side=>snapshot.media[side]?.url!==next.media[side]?.url);
  const t=position(),resume=playing;
  if(reload){releaseNeighbors();cancelSteps();scrubbing=pendingScrub=false;pause();loading=true;playerAvailable(false);playerStatus('正在载入视频…',true);}
  try{
    // Reserve each display ratio before assigning sources or waiting for metadata.
    for(const [side,media] of Object.entries(next.media))$(side).style.setProperty('--video-aspect',media.display_ratio);
    const exported=next.media.rendered;
    rendered.parentElement.hidden=!exported;
    $('layout').hidden=!exported;
    if(!exported){
      $('compare').className='compare single';
      $('wipeControl').hidden=true;
      $('playerShell').dataset.layout='single';
      if(rendered.hasAttribute('src')){rendered.removeAttribute('src');rendered.load();}
    }else if($('compare').classList.contains('single')){
      $('layout').querySelector('[data-layout="pair"]').click();
    }
    $('compare').style.setProperty('--aspect',next.media.original.display_ratio);
    const l={...labels(),...next.labels};document.title=next.title;$('title').textContent=next.title;
    drawVideoMetadata(next);
    $('originalLabel').textContent=l.original;
    $('renderedLabel').textContent=next.video_state?.dirty?'上次导出':l.rendered;
    $('wipeRenderedLabel').textContent=$('renderedLabel').textContent;
    $('mediaInfo').parentElement.hidden=!exported;
    $('mediaInfo').textContent=exported?`${exported.source} · ${exported.width} × ${exported.height}`:'';
    $('mediaInfo').title=`快照 ${new Date(next.generated_at).toLocaleString()} · ${next.timeline.length} 条字幕 · ${(exported||next.media.original).frame_rate} fps`;
    snapshot=next;window.PREVIEW_SNAPSHOT=next; // Read-only diagnostic state for browser checks.
    $('seek').max=duration();
    const role=$('role').value;$('role').replaceChildren(new Option('全部',''),...[...new Set(next.timeline.flatMap(e=>e.font_roles))].map(r=>new Option(next.content.role_labels?.[r]||r,r)));if([...$('role').options].some(o=>o.value===role))$('role').value=role;
    if(!next.timeline.some(e=>e.id===selected))selected=next.timeline[0]?.id||'';
    detail();draw(true);
    if(reload){
      await Promise.all(Object.entries(next.media).map(([side,media])=>loadVideo($(side),media.url)));
      playerAvailable(true);seek(t,{follow:false});original.playbackRate=rendered.playbackRate=+$('rate').value;
      loading=false;playerStatus();if(resume)play();
    }
    updateTime();
    drawNavigation();
  }catch(error){playerStatus('视频载入失败：'+error.message);throw error;}finally{loading=false;}
}
function syncState(state,message=''){
  if(refreshPending)state='building';
  const checking=state==='checking',pending=checking||state==='building',button=$('refresh');
  button.dataset.state=state;button.disabled=pending;
  button.setAttribute('aria-busy',String(pending));
  const indicator=button.querySelector('[data-icon]'),symbol=pending?'spinner':state==='ready'?'check':'restart';
  if(indicator.dataset.icon!==symbol){icon(indicator,symbol);indicator.dataset.icon=symbol;}
  $('syncStatus').textContent=checking?'检查中':pending?'同步中':state==='ready'?(snapshot?.stills?.live?'预览已更新':'已同步'):'重试同步';
  controlHint('refresh',checking?'正在检查输入':pending?'正在同步':state==='ready'?'已同步，重新检查输入':'同步失败，点击重试');
  $('syncMessage').hidden=pending||!message;$('syncMessage').textContent=message;
}
async function sync(){
  if(busy||refreshPending)return;busy=true;
  try{
    const state=await json('status.json');
    if(!snapshot||!mediaReady||state.state==='ready'&&state.revision!==snapshot.revision)await apply(await json('snapshot.json'));
    syncState(state.state,state.state==='ready'||state.state==='building'?'':'同步失败：'+state.message+(snapshot?'。当前显示已有快照。':'。尚未载入可用快照。'));
  }catch(error){syncState('error','同步不可用：'+error.message+(snapshot?'。已有画面可能过期。':'。尚未载入可用快照。'));}
  finally{busy=false;}
}
function togglePlay(){playing?pause():play();}
$('play').onclick=togglePlay;
$('replay').onclick=replay;$('event').onchange=()=>jump($('event').value);
$('loop').onclick=()=>{if(!selectedEvent()||loading)return;loopState(!looping);if(looping)replay();};
$('previous').onclick=()=>stepCaption(-1);
$('next').onclick=()=>stepCaption(1);
for(const [id,step] of [['back',-1],['forward',1]])$(id).onclick=()=>{if(mediaReady)seek(position()+step/(snapshot.media.rendered||snapshot.media.original).fps);};
function beginScrub(){
  if(scrubbing||!mediaReady)return;
  pendingScrub=pendingStep!==undefined;
  cancelSteps();
  scrubbing=true;hold();
}
function flushScrub(){
  pendingScrub=false;
  seek(position(),{follow:false});
}
function endScrub(){
  if(!scrubbing)return;
  if(pendingScrub)flushScrub();
  scrubbing=false;
  updateTime();startWhenReady();
}
function hideSeekPreview(){$('seekPreview').hidden=true;}
function showSeekPreview(event){
  if(!mediaReady)return;
  const slider=$('seek'),preview=$('seekPreview'),rect=slider.getBoundingClientRect();
  // The native range maps time between the two extreme thumb centers.
  const radius=parseFloat(getComputedStyle(slider).getPropertyValue('--thumb-size'))/2;
  const width=rect.width-2*radius;
  if(width<=0)return;
  const total=Number(slider.max);
  const fraction=event?Math.max(0,Math.min(1,(event.clientX-rect.left-radius)/width)):slider.valueAsNumber/total;
  preview.style.setProperty('--x',`${radius+fraction*width}px`);
  preview.firstElementChild.textContent=preciseTime(fraction*total);
  preview.hidden=false;
}
$('seek').onpointerenter=$('seek').onpointermove=e=>{
  if(!scrubbing&&e.pointerType!=='touch')showSeekPreview(e);
};
$('seek').onpointerdown=e=>{beginScrub();showSeekPreview(e);};
$('seek').onpointerleave=()=>{if(!scrubbing)hideSeekPreview();};
$('seek').onpointerup=e=>{if(e.pointerType==='touch'||!$('seek').matches(':hover'))hideSeekPreview();};
$('seek').onkeydown=e=>{if(['Home','End','PageUp','PageDown'].includes(e.key))beginScrub();};
$('seek').oninput=()=>{
  if(!$('seekPreview').hidden)showSeekPreview();
  if(!scrubbing){seek(+$('seek').value);return;}
  followTimeline();pendingScrub=true;
};
document.addEventListener('pointerup',endScrub);$('seek').onkeyup=endScrub;
$('seek').onpointercancel=$('seek').onblur=()=>{hideSeekPreview();endScrub();};
window.addEventListener('resize',hideSeekPreview);
document.addEventListener('fullscreenchange',hideSeekPreview);
$('rate').onchange=()=>original.playbackRate=rendered.playbackRate=+$('rate').value;
for(const button of $('layout').querySelectorAll('[data-layout]'))button.onclick=()=>{
  const layout=button.dataset.layout;$('compare').className='compare '+layout;$('playerShell').dataset.layout=layout;$('wipeControl').hidden=layout!=='wipe';
  for(const item of $('layout').querySelectorAll('button'))item.setAttribute('aria-pressed',String(item===button));
};
$('wipe').oninput=()=>$('compare').style.setProperty('--wipe',$('wipe').value+'%');
async function fullscreen(){try{if(document.fullscreenElement=== $('playerShell'))await document.exitFullscreen();else if($('playerShell').requestFullscreen)await $('playerShell').requestFullscreen();else throw Error('当前浏览器不支持全屏');}catch(error){playerStatus('无法切换全屏：'+error.message);}}
$('fullscreen').onclick=fullscreen;
document.addEventListener('fullscreenchange',()=>{hideTooltip();const active=document.fullscreenElement===$('playerShell');icon($('fullscreen'),active?'exitFullscreen':'fullscreen');controlHint('fullscreen',active?'退出全屏':'进入全屏');});
$('compare').onclick=()=>{togglePlay();$('playerShell').focus({preventScroll:true});};
const shortcuts=new Map();
for(const control of document.querySelectorAll('[aria-keyshortcuts]')){
  if(control.closest('dialog')||control===$('sendComment'))continue;
  for(const key of shortcutKeys(control))shortcuts.set(key.toLowerCase(),control);
}
document.addEventListener('keydown',e=>{
  if(e.defaultPrevented||e.isComposing||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
  if($('imageDialog').open)return;
  if(e.target===$('search')&&e.key==='Escape'){
    e.preventDefault();$('playerShell').focus({preventScroll:true});return;
  }
  if(e.target.closest('#commentForm')){
    if(e.key!=='Escape')return;
  }else if(e.target.matches('input:not([type=range]),select,textarea')||e.target.isContentEditable)return;
  if(e.target===$('wipe')&&e.key.startsWith('Arrow'))return;
  if(e.key===' '&&e.target.closest('button,summary,a'))return;
  const control=shortcuts.get(e.key===' '?'space':e.key.toLowerCase());
  if(!control||control.closest('[hidden]'))return;
  if(document.fullscreenElement&&control===$('search'))return;
  // Repeating a key at a list boundary must not start scrolling the page.
  if(control.disabled){
    if(mediaReady&&e.key.startsWith('Arrow'))e.preventDefault();
    return;
  }
  e.preventDefault();
  if(e.repeat&&!['seek','back','forward','previous','next','rate'].includes(control.id))return;
  if(e.repeat&&e.key.startsWith('Arrow'))repeatingArrow=e.key;
  if(control===$('search')){
    control.focus();control.select();
  }else if(control===$('rate')||control===$('seek')){
    const step=e.key===shortcutKeys(control)[0]?-1:1;
    if(control===$('seek'))skip(step);
    else{
      control.selectedIndex=Math.max(0,Math.min(control.options.length-1,control.selectedIndex+step));
      control.dispatchEvent(new Event('change'));
    }
  }else control.click();
});
document.addEventListener('keyup',e=>{
  if(e.key===repeatingArrow)finishSteps();
});
for(const id of ['search','role'])$(id).addEventListener('input',()=>{if(snapshot)draw();});
$('closeImage').onclick=()=>$('imageDialog').close();$('imageDialog').onclick=e=>{if(e.target===$('imageDialog'))$('imageDialog').close();};
$('refresh').onclick=async()=>{
  if(refreshPending)return;
  refreshPending=true;syncState('building');
  try{
    const r=await fetch('/api/rebuild',{method:'POST',headers:{'X-Preview-Rebuild':'1'}}),data=await r.json();
    if(!r.ok)throw Error(data.message);
    refreshPending=false;await sync();
  }catch(error){refreshPending=false;syncState('error','同步失败：'+error.message);}
};
for(const type of ['ended','error','waiting','canplay','seeked']){
  $('compare').addEventListener(type,({target:video})=>{
    if(video.hidden){
      if(type==='error')disablePredecode();
      return;
    }
    if(type==='ended'){if(video.ended&&pendingStep===undefined)pause();}
    else if(type==='error'){pause();playerStatus('视频加载失败，请检查服务和配置输入。');}
    else if(type==='waiting'){
      if(playing&&!video.paused&&video.readyState<HTMLMediaElement.HAVE_FUTURE_DATA)hold();
    }else{
      if(pendingStep!==undefined&&!videos().some(v=>v.seeking))flushStep();
      startWhenReady();
    }
  },true);
}
function tick(now){
  if(mediaReady&&!loading){
    if(scrubbing&&pendingScrub){
      // The slider follows the pointer even while the previous pair is decoding.
      if(videos().some(v=>v.seeking))updateTime();
      else flushScrub();
    }else if(playing&&!original.paused){
      const e=selectedEvent();
      if(looping&&e&&original.currentTime>=e.end)seek(e.start,{follow:false});
      else if(sentencePlayback&&e&&original.currentTime>=e.end){pause();seek(e.end,{follow:false});}
      else if(snapshot.media.rendered)alignPlayback();
      updateTime();
    }
    warmNeighbors(now);
  }
  requestAnimationFrame(tick);
}
async function initialize(){
  const embedded=JSON.parse($('initialSnapshot').textContent);
  if(embedded){
    busy=true;
    try{await apply(embedded);}catch(error){syncState('error','视频载入失败：'+error.message);}finally{busy=false;}
  }
  await sync();
}
initialize();setInterval(sync,1000);requestAnimationFrame(tick);document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync();});
