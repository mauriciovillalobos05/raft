const result=await artifactSession.run(async ({presentation})=>{
const C={navy:'#132B43',teal:'#147D82',ink:'#182D40',muted:'#506578',light:'#E6EDF2',paper:'#FFFFFF',amber:'#9A661B',red:'#AE4F3C',pale:'#F3F7F9'};
const font='Arial';
function text(s,t,x,y,w,h,size=32,color=C.ink,bold=false,align='left'){
 let a=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 a.text=t;a.text.style={fontFamily:font,fontSize:size,color,bold,alignment:align};return a;
}
function box(s,t,x,y,w,h,color=C.teal,fill='#FFFFFF',size=29){let a=s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:color,width:2}});a.text=t;a.text.style={fontFamily:font,fontSize:size,color,bold:true,alignment:'center',verticalAlignment:'middle'};return a;}
function link(s,a,b,color=C.teal){const vertical=b.position.top>a.position.top+150; return s.shapes.connect(a,b,{kind:'straight',fromSide:vertical?'bottom':'right',toSide:vertical?'top':'left',line:{fill:color,width:3},tail:{type:'arrow',width:'med',length:'med'}});}
function table(s,values,x,y,width,height,widths,size=25){let t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height,values,columnWidths:widths});t.borders.assign({fill:C.light,width:1,style:'solid'});for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){let cell=t.getCell(r,c);cell.fill=r===0?C.navy:(r%2===0?C.pale:'#FFFFFF');cell.text.style={fontFamily:font,fontSize:size,color:r===0?'#FFFFFF':C.ink,bold:r===0};}return t;}
function frame(s,i){s.setViewportSize(1600,900);s.background.fill='#FFFFFF';text(s,String(i+1).padStart(2,'0'),1460,825,65,34,21,C.muted);text(s,D.slides[i].title,72,66,1420,130,46,C.navy,true);text(s,D.slides[i].refs.join(' · '),78,830,1250,30,18,C.muted);s.speakerNotes.text=D.slides[i].notes;}
function bar(s,values,cats,x,y,w,h,max,color=C.teal,format='0.0'){
 let c=s.charts.add('bar',{position:{left:x,top:y,width:w,height:h},categories:cats,series:[{name:'Media',values,fill:color,valuesFormatCode:format}],barOptions:{direction:'column',gapWidth:100},hasLegend:false,chartFill:'#FFFFFF',plotAreaFill:'#FFFFFF',xAxis:{visible:true,textStyle:{typeface:font,fontSize:24,fill:C.ink},line:{fill:C.light,width:1}},yAxis:{visible:true,min:0,max,majorGridlines:{fill:C.light,width:1},textStyle:{typeface:font,fontSize:21,fill:C.muted},numberFormatCode:'0'},dataLabels:{showValue:true,position:'outEnd',numberFormatCode:format,textStyle:{typeface:font,fontSize:27,fill:C.ink,bold:true}}});return c;
}
// Preserve the existing slide objects as the basis of the redesign.
const old=await presentation.inspect({kind:'chart,table',maxChars:30000});for(const r of old.records??[])if(r.kind==='chart'||r.kind==='table')presentation.delete(r.id);
while(presentation.slides.items.length<13)presentation.slides.add();
for(let i=0;i<13;i++){let s=presentation.slides.items[i];s.shapes.deleteAll();frame(s,i);}
let s=presentation.slides.items[0];s.shapes.deleteAll();s.background.fill=C.navy;
text(s,'AVANCES DE INVESTIGACIÓN',78,80,1300,50,23,'#94C9CA',true);
text(s,'Migración poscuántica\nen Raft',76,210,1440,220,78,'#FFFFFF',true);
text(s,'Transporte verificable y continuidad del servicio\nen un almacén clave-valor replicado',80,485,1380,145,37,'#DBE6ED');
text(s,'Mauricio Villalobos',80,738,1000,48,28,'#FFFFFF',true);
text(s,'Reunión con la dirección de estancia de investigación · 16 de noviembre de 2026',80,797,1420,48,23,'#BACBD7');
s=presentation.slides.items[1];
text(s,'Riesgo operativo',78,218,620,55,30,C.teal,true);
text(s,'Una mayoría de procesos vivos\npuede perder la capacidad\nde confirmar operaciones.',78,295,720,195,42,C.ink,true);
text(s,'Pregunta de investigación',78,570,680,50,29,C.teal,true);
text(s,'¿Qué costo introduce la política híbrida\ny qué secuencia preserva el progreso?',78,633,750,135,32);
text(s,'q = ⌊N/2⌋ + 1',930,255,570,90,52,C.navy,true);
text(s,'3 nodos necesitan 2 votos',930,370,590,55,30);
text(s,'M − f ≥ q',930,497,570,90,52,C.teal,true);
text(s,'Factibilidad de una mayoría compatible.\nSupone comunicación y logs adecuados.\nNo garantiza una latencia de recuperación.',930,610,590,145,27,C.muted);
s=presentation.slides.items[2];
let direct=box(s,'Cliente directo\nKVClient',80,242,325,100);let browser=box(s,'Navegador\nAPI cliente / UI operador',80,487,325,115,C.amber,'#FFFFFF',26);let gate=box(s,'Gateway\nFastAPI + WSS',570,487,325,115,C.amber);
let a=box(s,'A\nLíder',1135,225,300,105),b=box(s,'B\nSeguidor',1015,515,220,105),c=box(s,'C\nSeguidor',1320,515,220,105);
link(s,direct,a);link(s,browser,gate,C.amber);link(s,gate,a);link(s,a,b);link(s,a,c);
text(s,'RPC híbrida obligatoria',540,235,520,45,27,C.teal,true);
text(s,'HTTPS/WSS\nclásico',417,463,150,80,20,C.amber);
text(s,'RPC híbrida',890,365,230,45,25,C.teal,true);
text(s,'Replicación y voto\nRPC híbrida',1120,375,380,90,25,C.teal,true);
text(s,'Frontera evaluada: establecimiento de claves RPC',80,710,1435,52,32,C.navy,true);
text(s,'Certificados clásicos. Datos almacenados fuera del alcance. La UI muestra solo metadatos.',80,773,1440,45,26,C.muted);
s=presentation.slides.items[3];
const xs=[80,460,840,1220];const blocks=[['Identidad','Certificado mTLS'],['Negociación','ServerHello final'],['Política','Clase derivada del rol'],['Operación','Método autorizado']];let nodes=[];
blocks.forEach((v,i)=>{text(s,'0'+(i+1),xs[i],232,300,55,32,C.teal,true);nodes.push(box(s,v[0],xs[i],310,300,90,C.teal,'#F3F7F9',31));text(s,v[1],xs[i],435,300,85,26);});for(let i=0;i<3;i++)link(s,nodes[i],nodes[i+1]);
text(s,'hybrid-verified requiere evidencia en ambos extremos y cobertura de la ruta.',80,580,1410,100,37,C.navy,true);
text(s,'Nodos: voto y health check con replicación. Clientes: operaciones KV.\nOperadores: telemetría. El log crudo no tiene exposición remota.',80,716,1400,95,28,C.muted);
s=presentation.slides.items[4];
table(s,[['Diseño','Rendimiento estable','Migración y enlaces'],['Repetición','15 ensayos × 3 perfiles','5 bloques × 8 escenarios'],['Carga','1 KiB · concurrencia 1 y 8','Tráfico continuo · 1 KiB'],['Medición','5 s de calentamiento + 30 s','Fallo hasta líder y commit'],['Control de replicación','Espera de 10 ms','Espera de 100 ms entre rondas'],['Evidencia conservada','93 141 transacciones','839 transacciones · 70 verificaciones']],80,222,1440,420,[360,540,540],25);
text(s,'Escritura + commit por mayoría + lectura correcta',80,685,1420,60,36,C.teal,true);
text(s,'Un solo host. IC del 95% por ensayo, con 10 000 remuestras bootstrap. Semilla 20261105.',80,773,1440,45,25,C.muted);
s=presentation.slides.items[5];
text(s,'KV ops/s · concurrencia 8 · 15 ensayos por perfil',80,210,1420,45,27,C.muted);
bar(s,[89.791,86.036,89.974],['Clásico','Preferido','Policy'],75,285,780,365,105,C.teal,'0.00');
table(s,[['Perfil','IC 95% de la media'],['Clásico','85.918 a 94.203'],['Preferido','81.483 a 90.623'],['Policy','86.144 a 94.370']],910,310,610,282,[205,405],25);
text(s,'Policy − clásico: +0.182 KV ops/s',80,675,1440,60,39,C.navy,true);
text(s,'IC 95% [−1.326, 1.308]. Incluye cero: no demuestra superioridad ni equivalencia.',80,754,1440,70,28,C.muted);
s=presentation.slides.items[6];
text(s,'Capacidad primero',80,220,660,60,34,C.teal,true);text(s,'Exigencia antes de actualizar C',850,220,680,60,34,C.red,true);
text(s,'C pasa a híbrido y después se exige policy.',80,291,670,90,28);text(s,'A y B exigen policy, C permanece clásico.',850,291,670,90,28);
let B=box(s,'B\npolicy',100,400,190,100),CC=box(s,'C\npolicy',485,400,190,100);link(s,B,CC);let BB=box(s,'B\npolicy',880,400,190,100),CCC=box(s,'C\nclásico',1265,400,190,100,C.red);text(s,'Enlace\nrechazado',1090,413,175,90,24,C.red,true,'center');
text(s,'5/5',80,552,350,100,78,C.teal,true);text(s,'0/5',850,552,350,100,78,C.red,true);
text(s,'Recuperación tras detener al líder',80,663,700,60,30);text(s,'Recuperación dentro de 12 s',850,663,650,60,30);
text(s,'Resultado exploratorio. Membresía fija N=3, mayoría=2. Después se reparó C en early-strict.',80,770,1440,50,25,C.muted);
s=presentation.slides.items[7];
text(s,'Ejecución de elección (ms)',80,215,700,50,32,C.teal,true);text(s,'Fallo hasta commit verificado (ms)',850,215,700,50,32,C.navy,true);
bar(s,[510.25,186.67],['Nueva por RPC','Reutilizada'],80,300,660,290,600,C.teal,'0.00');
bar(s,[7160.89,7953.59],['Nueva por RPC','Reutilizada'],850,300,660,290,10000,'#61788F','0.00');
text(s,'Δ −323.58 ms',80,635,680,58,38,C.teal,true);text(s,'Δ +792.70 ms',850,635,680,58,38,C.navy,true);
text(s,'IC 95% [−330.99, −312.92]',80,700,720,50,27);text(s,'IC 95% [−706.27, 2317.31]',850,700,720,50,27);
text(s,'Pooled − fresh, 5 pares con retraso B–C. Reutilización precalentada solo en el benchmark.',80,780,1440,40,24,C.muted);
s=presentation.slides.items[8];
text(s,'Demostración con registros · upgrade-first · ensayo 1',80,212,1440,45,27,C.teal,true);
let t0=box(s,'0 s\nSolicitud de parada de A',80,310,420,120,C.navy,'#F3F7F9',29);let t1=box(s,'6.486 s\nNuevo líder observado',590,310,420,120,C.navy,'#F3F7F9',29);let t2=box(s,'6.664 s\nCommit y lectura verificados',1100,310,420,120,C.teal,'#F3F7F9',29);link(s,t0,t1);link(s,t1,t2);
table(s,[['Snapshot de recuperación','Nodo B','Nodo C'],['Estado','Líder','Seguidor'],['Término / commit_index','3 / 35','3 / 35'],['Grupo observado','X25519MLKEM768','X25519MLKEM768']],80,505,1440,248,[580,430,430],26);
text(s,'Traza ilustrativa, no promedio. El ensayo early-strict del mismo bloque no recuperó en 12 s.',80,783,1435,40,24,C.muted);
s=presentation.slides.items[9];
text(s,'Medido',80,215,450,55,35,C.teal,true);text(s,'Implementado',590,215,450,55,35,C.navy,true);text(s,'Pendiente',1100,215,450,55,35,C.amber,true);
text(s,'RPC autenticadas y\npolítica híbrida\n\nCampañas N=3\ncon artefactos completos',80,305,440,300,32);
text(s,'Evaluador N=5\nTemporización por bloque\nSeparación de componentes\n\n9 pruebas unitarias\naprobadas en esta revisión',590,305,440,340,30);
text(s,'Smoke y piloto reales\nCampañas N=5 y enlaces\nValidación multihost\n\n0 ensayos nuevos\nejecutados',1100,305,440,340,30);
text(s,'Los intentos del 10 de noviembre se bloquearon antes de medir.',80,690,1440,65,37,C.navy,true);
text(s,'Restricciones de sockets y registro previo en Git. Ningún timeout nuevo está validado.',80,776,1440,45,26,C.muted);
s=presentation.slides.items[10];
table(s,[['Límite actual','Consecuencia para la interpretación'],['Un host, carga fija, pocos bloques','La generalización a producción sigue abierta.'],['Relay por fragmentos y controlador especial','No representa pérdida IP ni tráfico productivo completo.'],['Lectura local e historial parcial','No prueba linealizabilidad general ni durabilidad eléctrica.'],['Navegador y firmas clásicos','La afirmación híbrida se limita al establecimiento RPC.'],['Callback privado y reinicios de política','Faltan portabilidad y endurecimiento operativo.']],80,225,1440,480,[595,845],27);
text(s,'Los resultados sostienen una evaluación local de integración y migración.',80,755,1440,70,34,C.teal,true);
s=presentation.slides.items[11];
text(s,'01',80,230,120,75,46,C.teal,true);text(s,'Validar el nuevo evaluador',220,235,1260,55,36,C.navy,true);text(s,'Predicciones registradas, smoke real y piloto con criterios previos.',220,309,1260,65,30);
text(s,'02',80,425,120,75,46,C.teal,true);text(s,'Completar campañas comparables',220,430,1260,55,36,C.navy,true);text(s,'15 bloques de enlaces y 10 por brazo N=5. Conservar errores y censura.',220,505,1280,75,30);
text(s,'03',80,620,120,75,46,C.teal,true);text(s,'Evaluar generalización y operación',220,625,1260,55,36,C.navy,true);text(s,'Varios hosts, consistencia, persistencia y ciclo de credenciales.',220,700,1260,65,30);
text(s,'Impacto esperado: criterios medibles para migrar servicios replicados con información sensible.',80,790,1440,40,23,C.muted);
s=presentation.slides.items[12];
text(s,'Evidencia del proyecto',80,210,1435,55,33,C.teal,true);
text(s,'R1–R2   Política de transporte, autenticación y autorización\nR3          Línea base aleatorizada e intervalos de confianza\nR4–R5   Migración, enlaces y trazas de ensayos reales\nR6–R7   Evaluador pendiente y pruebas de regresión',80,290,1440,240,30);
text(s,'Fundamentos',80,560,1440,55,33,C.teal,true);
text(s,'F1   Ongaro y Ousterhout (2014) · Raft\nF2   NIST FIPS 203 (2024) · ML-KEM\nF3   OpenSSL 3.6 · Grupos híbridos y configuración',80,630,1440,155,29);
text(s,'Referencias completas y rutas de código en las notas y en la guía de estudio.',80,795,1380,34,22,C.muted);
nodeRepl.write({slides:presentation.slides.items.length});
},{artifactType:'presentation',artifactRef:'artifact_maqg3NnXZFI5zvQulWBEPyXr4BVD0kvV',title:'Migración poscuántica en Raft · Avances para dirección de investigación'});
nodeRepl.write(result);
