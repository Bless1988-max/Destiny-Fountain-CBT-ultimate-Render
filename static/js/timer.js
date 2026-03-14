
let time=1200;
function startTimer(){
let timer=setInterval(function(){
document.getElementById("timer").innerHTML="Time Remaining: "+time+" seconds";
time--;
if(time<=0){
clearInterval(timer);
document.getElementById("examForm").submit();
}
},1000)
}
window.onload=startTimer;
