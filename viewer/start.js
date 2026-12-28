if(new URLSearchParams(location.search).get('survey')==='1'){
  await import('./survey.js');
}else{
  await import('./app.js');
}
