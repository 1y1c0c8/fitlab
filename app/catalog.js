/* FitLab 衣物目錄：GU／UNIQLO 台灣官網「實際商品平量尺寸」（2026-12-02 抓取）。
   上衣：cw 胸寬(平放) L 衣長 sh 肩寬 yk 連肩袖長；褲：w 腰(商品) h 臀 th 大腿寬(平放) rise 褲檔 hem 褲口寬(平放) ins 股下。
   這裡只有公開的商品資料，個人身體數據與衣櫃存在使用者自己的瀏覽器。 */
(function(){
const SZ=["XS","S","M","L","XL","XXL","3XL"], SZU=["XS","S","M","L","XL","XXL","3XL","4XL"];
function tbl(sizes,cols){const o={};sizes.forEach((s,i)=>{o[s]={};for(const k in cols){const v=cols[k][i];if(v!=null)o[s][k]=v}});return o}
const COLORS={CREAM:"#e9e0c8","DARK BROWN":"#4b3427",OLIVE:"#66673a",GRAY:"#8e9092","LIGHT GRAY":"#c8c9c5","LIGHT KHAKI":"#cdbf9c","DARK GRAY":"#46484a","DARK GREEN":"#34473a",RED:"#9e2a2b",BLACK:"#1c1c1d",NAVY:"#1f2a44","NEAR-BLACK NAVY":"#1c2130",BLUE:"#7f9dc2",BROWN:"#6f4a32",WINE:"#5e1f2b",KHAKI:"#a8946c",LIGHT:"#dcdad2"};
const TOPS={
 none:{name:"（無）"},
 tee349488:{name:"GU 休閒風T恤(5分袖) 349488",sleeve:"short",sizes:tbl(SZ,{cw:[53,56,59,62,66,70,74],L:[66,68,70,73,75,77,78],sh:[52,55,58,61,65,69,73],yk:[51,52.5,54.5,56.5,58.5,60.5,62.5]}),colors:["GRAY","LIGHT GRAY","LIGHT KHAKI"]},
 muji:{name:"MUJI 水洗粗織橄欖球五分袖T（僅 M 實測）",sleeve:"short",sizes:{M:{cw:55.5,L:71,sh:58,yk:50}},colors:["DARK GRAY","DARK GREEN"]},
 dry359075:{name:"GU DRY羅馬布圓領T(5分袖) 359075",sleeve:"short",sizes:tbl(SZ,{cw:[49,52,55,58,62,66,70],L:[66,68,70,73,75,77,78],sh:[46,47,49,50,52,54,56],yk:[47,48.5,50.5,52.5,54.5,56.5,57.5]}),colors:["CREAM","DARK BROWN","OLIVE"]},
 ls361524:{name:"GU 柔軟棉質圓領T(長袖) 361524",sleeve:"long",sizes:tbl(SZ,{cw:[46,49,52,55,59,63,67],L:[66,68,70,73,75,77,78],sh:[41,42.5,44,45.5,47.5,49.5,51.5],yk:[76,78,80.5,83,85.5,87.5,88.5]}),colors:["LIGHT GRAY","DARK BROWN","RED"]}
};
const OUTERS={
 none:{name:"（無）"},
 s352975:{name:"GU 開領襯衫(5分袖) 352975",sleeve:"short",sizes:tbl(SZ,{cw:[52.5,55.5,58.5,61.5,65.5,69.5,73.5],L:[67,69,71,74,76,78,79],sh:[46,47.5,49,50.5,52.5,54.5,56.5],yk:[51,52.5,54.5,56.5,58.5,60.5,61.5]}),colors:["LIGHT GRAY","BLACK"]},
 s344935:{name:"GU DRY開領襯衫(5分袖) 344935",sleeve:"short",sizes:tbl(SZ.slice(0,6),{cw:[53,56,59,62,66,70],L:[68,70,72,75,77,79],sh:[47,48.5,50,51.5,53.5,55.5],yk:[50,51.5,53.5,55.5,57.5,59.5]}),colors:["LIGHT"]},
 s349078:{name:"GU 開領襯衫(5分袖)涼感 349078",sleeve:"short",sizes:tbl(SZ,{cw:[52.5,55.5,58.5,61.5,65.5,69.5,73.5],L:[67,69,71,74,76,78,79],sh:[46,47.5,49,50.5,52.5,54.5,56.5],yk:[50.5,52,54,56,58,60,61]}),colors:["NAVY"]},
 uq486614:{name:"UNIQLO Easy Care柔軟休閒襯衫 486614",sleeve:"long",sizes:tbl(SZU,{cw:[53,56,59,62,66,69,73,77],L:[66.5,68.5,70.5,72.5,74.5,76.5,77.5,78.5],sh:[50.5,52,53.5,55,57,58,59,61],yk:[79.5,81.5,84,86.5,89,91,92,93]}),colors:["OLIVE","BROWN","WINE","KHAKI"]},
 fl360389:{name:"GU 法蘭絨格紋襯衫 360389",sleeve:"long",plaid:true,sizes:tbl(SZ,{cw:[53,56,59,62,66,70,74],L:[72,74,76,79,81,83,84],sh:[46,47.5,49,50.5,52.5,54.5,56.5],yk:[79.5,81.5,84,86.5,89,91,92]}),colors:["WINE","DARK BROWN","NAVY"]},
 cd360408:{name:"GU 細針織V領開襟外套 360408",sleeve:"long",knit:true,sizes:tbl(SZ,{cw:[51,54,57,60,64,68,72],L:[63,65,67,70,72,74,75],yk:[77.5,79.5,82,84.5,87,89,90]}),colors:["BROWN","NAVY","GRAY"]},
 jk361330:{name:"GU 仿皮工裝外套 361330",sleeve:"long",leather:true,sizes:tbl(SZ,{cw:[51,54,57,60,64,68,72],L:[66.5,68.5,70.5,73.5,75.5,77.5,78.5],sh:[42,43.5,45,46.5,48.5,50.5,52.5],yk:[80.5,82.5,85,87.5,90,92,93]}),colors:["DARK BROWN","BLACK"]}
};
const PANTS={
 p359784:{name:"GU 斜紋寬版直筒褲 359784",elastic:true,sizes:tbl(SZ,{w:[69,73,78,83,88,96,104],h:[95,99,104,109,114,122,128],th:[31,33,34,36,37.5,40,42],rise:[28,28,29,30,30,31,32],hem:[25,25,26,27,28,29,30],ins:[70.5,71.5,71.5,73.5,74.5,74.5,74.5]}),colors:["NEAR-BLACK NAVY"]},
 p360514:{name:"GU Carrot錐形牛仔褲 360514",elastic:true,denim:true,sizes:tbl(SZ,{w:[68,72,77,82,87,95,103],h:[108,112,117,122,127,135,142],th:[35.5,37,38,40,42,44,46],rise:[29,29,30,31,31,32,33],hem:[20,20,21,22,23,24,25],ins:[69.5,70.5,70.5,72.5,73.5,73.5,73.5]}),colors:["BLUE"]},
 uq487220:{name:"UNIQLO 打褶繭型寬褲 487220",sizes:tbl(SZU,{w:[72,78,84,90,98,106,112,118],h:[103.5,109.5,115.5,121.5,128,132.5,137.5,142],th:[33.5,35.5,37.5,39.5,41.5,43,44.5,46.5],rise:[29.5,30,31,32,32.5,33.5,34.5,35.5],hem:[20.5,21,22,23,23.5,24,24.5,25],ins:[69,71,73,75,75,75,75,75]}),colors:["DARK BROWN","DARK GRAY","BLACK"]},
 p362243:{name:"GU 打褶錐形褲 362243",sizes:tbl(SZ,{w:[68,73,78,82,86,93,100],h:[103,108,113,118,123,131,137],th:[33,35,37,38,40,42,44.5],rise:[29,30,30.5,31,32,33,34],hem:[22,22,23,24,24,25,26],ins:[71,72,72,74,75,75,75]}),colors:["DARK GRAY","KHAKI","BLACK"]},
 p360400:{name:"GU 寬版直筒長褲 360400",sizes:tbl(SZ,{w:[72,77,82,87,92,100,108],h:[94,99,104,109,114,122,129],th:[31.5,33,35,36,38,40.5,43],rise:[30,30,31,32,32,33,34],hem:[23,24,25,26,27,28,29],ins:[70,71,71,73,74,74,74]}),colors:["OLIVE","NAVY","BLACK"]}
};
window.FITLAB_CATALOG={COLORS,TOPS,OUTERS,PANTS,updated:"2026-12-02"};
})();
