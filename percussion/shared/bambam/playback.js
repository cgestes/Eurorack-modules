// Request media playback on a user gesture, before play(), AudioContext or resume().
// A restored WebKit tab can still report "playback" after losing its audio
// category. Send a new transition on first use and after leaving the page.
// https://bugs.webkit.org/show_bug.cgi?id=323104
let renewPlayback=true;
addEventListener('pagehide',()=>{renewPlayback=true});
document.addEventListener('visibilitychange',()=>{if(document.hidden)renewPlayback=true});
function requestBambamPlayback(){
  try{
    const session=navigator.audioSession;
    if(!session)return;
    if(renewPlayback&&session.type==='playback')session.type='ambient';
    if(session.type!=='playback')session.type='playback';
    renewPlayback=false;
  }catch{} // Some embedded browsers expose a read-only audio session.
}
