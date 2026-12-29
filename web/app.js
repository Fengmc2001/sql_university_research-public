"use strict";
const $ = id => document.getElementById(id);
const form = $("filters");
const usingAPI = document.documentElement.dataset.source === "api";
const copy = {
  ja: {
    demo:"架空の成績表　/　SQLite", title:"空欄は0点と同じ？",
    intro:"第1回の S01 と S02 は、読解がどちらも32点です。数学が空欄の S01 と、0点の S02 を比べてみてください。",
    sessionLabel:"試験", schoolLabel:"大学", programLabel:"専攻", gapsLabel:"空欄のある行のみ", reset:"リセット",
    known:"総点が確定した件数", completeLabel:"2科目そろった人の平均", filledLabel:"全員の空欄を0で埋めた場合",
    caption:"各科目は50点満点です。「—」は得点が未記録です。", group:"大学・専攻", read:"読解", math:"数学", total:"合計", zero:"0で補完",
    source:usingAPI?"Flask から SQLite に問い合わせています。":"公開版では SQLite で事前に集計した結果を表示しています。",
    save:"CSV を保存", reason:"2科目がそろったときだけ合計する", query:"SQL 全文 ↗",
    explain:"COUNT(score) は0点を数え、空欄を数えません。ここでは2科目の得点がそろった人だけで総点の平均を出しています。右側では、空欄を0として全員を分母にしています。2つの平均は対象が異なります。記録がない理由はこのデータからは分かりません。"
  },
  en: {
    demo:"Fictional records　/　SQLite", title:"When is a score really zero?",
    intro:"In round 1, S01 and S02 both scored 32 in reading. The math score for S01 is blank. S02 scored zero. Compare their totals.",
    sessionLabel:"Session", schoolLabel:"School", programLabel:"Program", gapsLabel:"Missing scores only", reset:"Reset",
    known:"Complete records", completeLabel:"Mean of complete totals", filledLabel:"Mean after filling blanks with zero",
    caption:"Each subject is worth 50 points. A dash means no score was recorded.", group:"School / field", read:"Reading", math:"Math", total:"Total", zero:"Zero-filled",
    source:usingAPI?"Flask runs the query against SQLite.":"This page shows results computed in SQLite at build time.",
    save:"Save CSV", reason:"A total requires two recorded scores", query:"Read the SQL ↗",
    explain:"COUNT(score) counts a zero and skips a null. The first mean includes only people with both scores. The second replaces every missing mark with zero and includes everyone in the filter. The denominators differ. The data cannot tell us why a score is missing."
  }
};
const labels = {
  ja:{session:["第1回","第2回"],all:"すべて",computing:"情報",design:"デザイン",languages:"言語",none:"該当する行はありません。",error:"データを読み込めませんでした。"},
  en:{session:["Round 1","Round 2"],all:"All",computing:"Computing",design:"Design",languages:"Languages",none:"No rows match these filters.",error:"Could not load scores."}
};
let lang = new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ja";
let snapshot;
let revision = 0;
let records = [];
function translate(){
  document.documentElement.lang=lang;
  document.title = copy[lang].title;
  $("home").href = "https://fengmc2001.github.io/" + (lang==="ja"?"ja/":"");
  for(const [name,value] of Object.entries(copy[lang])) $(name).textContent=value;
  for(const button of document.querySelectorAll("[data-lang]")) button.setAttribute("aria-pressed",String(button.dataset.lang===lang));
  for(const select of form.querySelectorAll("select")){
    for(const option of select.options){
      if(select.name==="session") option.textContent=labels[lang].session[option.index];
      else if(!option.value) option.textContent=labels[lang].all;
      else if(select.name==="program") option.textContent=labels[lang][option.value];
    }
  }
  $("repo").href="https://github.com/Fengmc2001/sql_university_research-public"+(lang==="en"?"/blob/main/README.en.md":"");
}
async function fetchData(url){
  const response=await fetch(url);
  if(!response.ok) throw Error("Query failed");
  return response.json();
}
async function query(){
  const data=new FormData(form);
  const options={
    session:data.get("session"),school:data.get("school"),
    program:data.get("program"),gaps:data.get("gaps")||"0"
  };
  if(usingAPI) return fetchData("api/scores?"+new URLSearchParams(options));
  if(!snapshot) snapshot=await fetchData("results.json");
  return snapshot.queries[Object.values(options).join("/")].map(key=>snapshot.rows[key]);
}
function mean(rows,field){
  return rows.length ? (rows.reduce((s,r)=>s+r[field],0)/rows.length).toFixed(1) : "—";
}
function render(rows){
  const completed=rows.filter(r=>r.total!==null);
  $("count").textContent=completed.length+" / "+rows.length;
  $("average").textContent=mean(completed,"total");
  $("naive").textContent=mean(rows,"zero_filled");
  $("status").textContent=rows.length?"":labels[lang].none;
  const items=rows.map(r=>{
    const row=document.createElement("tr");
    const head=document.createElement("th"); head.scope="row";head.textContent=r.id;
    row.append(head);
    row.insertCell().textContent=r.school+" · "+labels[lang][r.program];
    for(const field of ["reading","math","total","zero_filled"]){
      const cell=row.insertCell();
      cell.textContent=r[field]??"—";
      if(r[field]===null) cell.className=field==="total"?"missing":"gone";
    }
    return row;
  });
  $("records").replaceChildren(...items);
  $("save").disabled=!rows.length;
  records=rows;
}
async function refresh(){
  const turn=++revision;
  $("save").disabled=true;
  try{
    const rows=await query();
    if(turn===revision) render(rows);
  }catch{
    if(turn===revision){
      render([]);
      $("status").textContent=labels[lang].error;
    }
  }
}
for(const button of document.querySelectorAll("[data-lang]")){
  button.addEventListener("click",()=>{
    lang=button.dataset.lang;
    history.replaceState(null,"","?lang="+lang);
    translate();
    refresh();
  });
}
$("save").addEventListener("click",()=>{
  const fields=["id","school","program","session","reading","math","observed","total","zero_filled"];
  // Only fixed program and school codes and validated numbers can enter this CSV.
  const lines=[fields.join(","),...records.map(r=>fields.map(field=>r[field]??"").join(","))];
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([lines.join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"}));
  link.download="fictional-scores.csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
});
form.addEventListener("change",refresh);
form.addEventListener("submit",event=>event.preventDefault());
// The reset event fires before the browser restores the form controls.
form.addEventListener("reset",()=>setTimeout(refresh,0));
translate();
refresh();
