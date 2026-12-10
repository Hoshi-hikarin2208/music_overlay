const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('lyricsDesktop',{
 overlay:()=>ipcRenderer.send('overlay'),library:()=>ipcRenderer.send('library'),
 toggleClickThrough:()=>ipcRenderer.send('toggle'),
 onExit:fn=>ipcRenderer.on('exit-song',()=>fn()),onPause:fn=>ipcRenderer.on('pause-song',()=>fn()),onMode:fn=>ipcRenderer.on('mode',(_,v)=>fn(v))
});
