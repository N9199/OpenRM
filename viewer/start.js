if(new URLSearchParams(location.search).get('scan')==='1'){await import('./live.js');}else
if(new URLSearchParams(location.search).get('survey')==='1'){
  await import('./survey.js');
}else{
  await import('./app.js');
}
