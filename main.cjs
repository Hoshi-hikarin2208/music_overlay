const {app,BrowserWindow,ipcMain,globalShortcut,screen,protocol,net,Tray,Menu,nativeImage}=require('electron');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
protocol.registerSchemesAsPrivileged([{scheme:'lyrics',privileges:{standard:true,secure:true,supportFetchAPI:true,stream:true}}]);
let win,tray,overlay=false,clickThrough=true;
const root=()=>app.isPackaged?path.dirname(process.env.PORTABLE_EXECUTABLE_FILE||app.getPath('exe')):__dirname;
function mode(value){if(!win||win.isDestroyed())return;overlay=value;win.setIgnoreMouseEvents(false);if(value){const d=screen.getDisplayMatching(win.getBounds());win.setAlwaysOnTop(true,'screen-saver');win.setResizable(true);win.setBounds(d.bounds);win.setResizable(false);clickThrough=true;win.setIgnoreMouseEvents(true,{forward:true});win.webContents.send('mode',true);}else{win.setAlwaysOnTop(false);win.setResizable(true);win.setSize(820,640);win.setResizable(false);win.center();win.webContents.send('mode',false);win.show();win.focus();}}
app.whenReady().then(()=>{
 for(const folder of ['mp3','lrc'])fs.mkdirSync(path.join(root(),folder),{recursive:true});
 protocol.handle('lyrics',request=>{try{const u=new URL(request.url),rel=decodeURIComponent(u.pathname).replace(/^\/+/, '');if(u.hostname!=='app')return new Response('',{status:404});if(rel==='songs.json'){const songs=fs.readdirSync(path.join(root(),'mp3'),{withFileTypes:true}).filter(x=>x.isFile()&&/\.(mp3|wav|ogg|flac|m4a)$/i.test(x.name)).map(x=>x.name).sort();return new Response(JSON.stringify(songs),{headers:{'Content-Type':'application/json'}});}if(rel==='index.html')return net.fetch(pathToFileURL(path.join(__dirname,rel)).href);if(!/^(mp3|lrc)\/[^/\\]+$/.test(rel)||rel.includes('..'))return new Response('',{status:404});return net.fetch(pathToFileURL(path.join(root(),rel)).href);}catch{return new Response('',{status:404});}});
 win=new BrowserWindow({width:820,height:640,frame:false,transparent:true,backgroundColor:'#00000000',resizable:false,webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true,backgroundThrottling:false}});
 win.loadURL('lyrics://app/index.html');win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
 ipcMain.on('overlay',e=>{if(e.sender===win.webContents)mode(true)});ipcMain.on('library',e=>{if(e.sender===win.webContents)mode(false)});
 ipcMain.on('toggle',()=>{});
 const send=x=>win?.webContents.send(x);globalShortcut.register('CommandOrControl+Shift+X',()=>send('exit-song'));globalShortcut.register('CommandOrControl+Shift+P',()=>send('pause-song'));
 const icon=nativeImage.createFromPath(path.join(__dirname,'icon.png'));tray=new Tray(icon.resize({width:16,height:16}));tray.setToolTip('Floating Lyrics');tray.setContextMenu(Menu.buildFromTemplate([{label:'Return to library',click:()=>send('exit-song')},{label:'Pause / resume',click:()=>send('pause-song')},{label:'Quit',click:()=>app.quit()}]));tray.on('click',()=>send('exit-song'));
});app.on('will-quit',()=>globalShortcut.unregisterAll());app.on('window-all-closed',()=>app.quit());
