import json,re
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
P=Path(__file__).parent; D=json.loads((P/'content.json').read_text()); OUT=P.parent/'entrega'

def doc(title,subject):
 d=Document(); sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=Cm(2.0);sec.bottom_margin=Cm(2.0);sec.left_margin=Cm(2.2);sec.right_margin=Cm(2.2)
 for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
  s=d.styles[name];s.font.name='Arial';s.font.color.rgb=RGBColor(0,0,0);s.font.size=Pt(11)
  s.paragraph_format.space_after=Pt(7)
  for color in s.element.xpath('.//w:color'):
   for a in ['themeColor','themeTint','themeShade']:color.attrib.pop(qn('w:'+a),None)
 d.styles['Normal'].paragraph_format.line_spacing=1.08
 d.styles['Title'].font.size=Pt(25);d.styles['Title'].font.bold=True
 d.styles['Heading 1'].font.size=Pt(19);d.styles['Heading 1'].font.bold=True
 d.styles['Heading 2'].font.size=Pt(13);d.styles['Heading 2'].font.bold=True
 d.styles['Heading 2'].paragraph_format.space_before=Pt(10)
 d.styles['Heading 3'].font.size=Pt(11);d.styles['Heading 3'].font.bold=True
 for border in d.styles.element.xpath('.//w:pBdr'):
  border.getparent().remove(border)
 d.core_properties.title=title;d.core_properties.subject=subject;d.core_properties.author='Mauricio Villalobos'
 # Page numbers support navigation through the study guide.
 p=sec.footer.paragraphs[0];p.alignment=2
 r=p.add_run();r.font.size=Pt(9);fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');r._r.addnext(fld)
 return d

def para(d,t,boldlead=None):
 p=d.add_paragraph()
 if boldlead:p.add_run(boldlead+' ').bold=True
 p.add_run(t)
 return p

def heading(d,t,level=1):return d.add_heading(t,level)
def page(d):d.add_page_break()
def source(d,keys):
 p=para(d,'Fuentes: '+', '.join(keys)+'. Referencias completas al final.');p.paragraph_format.space_before=Pt(6)
 for r in p.runs:r.font.size=Pt(9)

a=doc('Pitch del proyecto de migración poscuántica en Raft','Discurso de cinco y dos minutos para la dirección de estancia')
a.add_paragraph('Pitch del proyecto de migración poscuántica en Raft','Title')
para(a,'Mauricio Villalobos · Dirección de estancia de investigación · 16 de noviembre de 2026')
para(a,'El proyecto integra transporte híbrido verificable en un almacén replicado y evalúa cómo migrarlo preservando un quórum compatible. Estos discursos presentan la aportación, los resultados medidos y el siguiente hito experimental.')
heading(a,'Versión principal de aproximadamente cinco minutos')
para(a,'588 palabras. Ritmo orientativo de 118 a 125 palabras por minuto, con pausas breves. La duración es estimada y debe ajustarse al ensayar.')
for i,t in enumerate(D['pitch5'].replace('Con ocho operaciones concurrentes','Con concurrencia ocho').split('\n\n')):
 if i==4: page(a)
 para(a,t)
page(a);heading(a,'Versión ejecutiva de aproximadamente dos minutos')
para(a,'255 palabras. Ritmo orientativo de 125 a 135 palabras por minuto. Puede exponerse sin recorrer todas las diapositivas.')
for t in D['pitch2'].split('\n\n'):para(a,t)
heading(a,'Claves para ensayar',2)
para(a,'Pausar después de la pregunta inicial y del contraste 5/5 frente a 0/5. Explicar el significado antes de citar siglas. Al cerrar, dejar claro que las campañas de cinco nodos siguen pendientes.')
para(a,'La versión principal acompaña una conversación breve sobre el proyecto. La presentación completa permite una exposición de unos 10 a 12 minutos y profundizar en arquitectura, metodología y evidencia. La guía contiene las fuentes y las respuestas para la discusión posterior.')
a.save(OUT/'Pitch_Raft_PQC.docx')

b=doc('Notas del presentador y guía de estudio de Raft poscuántico','Preparación para exponer y defender la investigación')
b.add_paragraph('Notas del presentador y guía de estudio','Title')
para(b,'Migración poscuántica en Raft',boldlead=None)
para(b,'Mauricio Villalobos · 16 de noviembre de 2026')
para(b,'Esta guía permite explicar la presentación y defender sus decisiones técnicas ante la dirección de estancia. El hilo central es que una política criptográfica modifica la comunicación disponible para formar quórum. El avance incluye un prototipo funcional y campañas locales de tres nodos. La extensión a cinco nodos está implementada, pero todavía no tiene resultados experimentales.')
heading(b,'Cómo preparar la reunión',2)
para(b,'Primero ensayar el pitch de cinco minutos. Después recorrer las diapositivas 1 a 12, dedicando más tiempo a las 6 a 10. La 13 sirve de respaldo documental. La exposición completa puede durar unos 10 a 12 minutos, sin preguntas.')
para(b,'Estudiar cada nota en este orden: idea principal, explicación sencilla y fundamento técnico. Las respuestas sugeridas delimitan lo que se puede defender con evidencia. Evitar memorizar cifras sin saber cuál es su unidad, muestra y condición experimental.')
heading(b,'Contenido de la guía',2)
for t in ['Notas de las 13 diapositivas, con preguntas y errores que conviene evitar.','Guion de demostración con una traza real guardada en el repositorio.','15 conceptos científicos y técnicos vinculados con la implementación.','15 preguntas difíciles con respuestas y respaldo documental.','Puntos débiles, forma profesional de explicarlos y catálogo de fuentes.']:para(b,t)
heading(b,'Distinción esencial',2)
para(b,'Medido: campañas N=3 y trazas conservadas. Implementado con pruebas unitarias: nuevo evaluador. Pendiente: smoke, piloto, campañas N=5 y validación multihost. Las pruebas unitarias actuales no sustituyen pruebas de integración ni una reproducción de los resultados históricos.')

labels=[('idea','Idea que debe recordar el director'),('explain','Qué explicar verbalmente'),('simple','Explicación sencilla'),('rigor','Conceptos y fundamento técnico'),('implementation','Detalles de implementación'),('question','Pregunta probable'),('answer','Respuesta sugerida'),('avoid','Errores que debo evitar')]
for s in D['slides']:
 page(b);heading(b,'Diapositiva '+str(s['number']),2);heading(b,s['title'])
 for key,label in labels:para(b,s[key],label+'.')
 source(b,s['refs'])

page(b);heading(b,'Guion de demostración con registros reales')
para(b,'Duración sugerida: 60 a 90 segundos. Esta demostración utiliza el ensayo 1 de upgrade-first conservado en el repositorio. Presentarla explícitamente como una revisión de evidencia registrada, sin simular una ejecución nueva.')
for label,t in [
 ('1 Identificar la intervención','En la diapositiva 9, señalar que A era líder en término 2 y que el reloj inicia cuando el controlador solicita SIGTERM. La terminación no equivale a un corte eléctrico.'),
 ('2 Separar los eventos','Explicar que el controlador detectó un líder nuevo a 6.486 s y una nueva transacción verificada a 6.664 s. La segunda medida incluye más trabajo y es la usada como recuperación del servicio.'),
 ('3 Mostrar la evidencia','El snapshot muestra a B como líder y C como seguidor, término 3 y commit_index 35 en ambos. Las observaciones de negociación indican X25519MLKEM768. No contar esos registros como conexiones únicas.'),
 ('4 Contrastar el caso incompatible','En early-strict del mismo bloque no hubo recuperación dentro de 12 s. B y C quedaron candidatos y sus índices de commit eran 18 y 12. La reparación posterior actualizó C.'),
 ('5 Cerrar con la limitación','Una traza explica el mecanismo. Las cuentas 5/5 y 0/5 resumen la muestra. Ninguna de las dos constituye una garantía general de disponibilidad o una prueba de linealizabilidad.')]:
 heading(b,label,2);para(b,t)
para(b,'Archivos: benchmarks/migration-results/rollout-upgrade-first-1.json y rollout-early-strict-1.json. Abrir las secciones failure y snapshot. Para nuevas ejecuciones usar un directorio de salida nuevo y las instrucciones de benchmarks/EVALUATION.md. No iniciar una campaña larga durante la exposición.')

for offset in range(0,15,5):
 page(b);heading(b,'Conceptos para dominar '+str(offset+1)+' a '+str(offset+5))
 for i,(name,definition,relation,refs) in enumerate(D['concepts'][offset:offset+5],offset+1):
  heading(b,str(i)+' '+name,2);para(b,definition);para(b,relation,'En este proyecto.');source(b,[refs])

for offset in range(0,15,5):
 page(b);heading(b,'Preguntas de defensa '+str(offset+1)+' a '+str(offset+5))
 for i,(q,ans,refs) in enumerate(D['questions'][offset:offset+5],offset+1):
  heading(b,str(i)+' '+q.replace('¿','').replace('?',''),2);para(b,ans);source(b,[refs])

page(b);heading(b,'Puntos débiles y cómo explicarlos')
for name,weak,defense in D['weaknesses']:
 heading(b,name,2);para(b,weak);para(b,defense,'Respuesta profesional.')

page(b);heading(b,'Fuentes del repositorio')
para(b,'Las referencias R identifican evidencia del proyecto. Las rutas son relativas a la raíz /Users/mauriciovillalobos/Research/quantum/raft. La fecha de preparación es 16 de noviembre de 2026. Las campañas completas corresponden a los registros de noviembre 5 y los intentos bloqueados a noviembre 10.')
for key,val in D['sources'].items():
 if key.startswith('R'):heading(b,key,2);para(b,val)
para(b,'Los manifiestos históricos completos conservan semilla, orden y hashes de funciones de medición. Los cambios posteriores del árbol de trabajo deben fijarse antes de una nueva campaña. Los resultados históricos no se atribuyen automáticamente a toda modificación actual.')
page(b);heading(b,'Fundamentos y alcance de las referencias')
for key,val in D['sources'].items():
 if key.startswith('F'):heading(b,key,2);para(b,val)
para(b,'F1 respalda las nociones de consenso, elección y mayoría. F2 define ML-KEM como mecanismo de encapsulación de claves. F3 documenta la configuración de grupos híbridos en OpenSSL. Estos fundamentos no certifican el prototipo ni demuestran originalidad frente al estado del arte.')
heading(b,'Datos que conviene recordar',2)
for t in ['Rendimiento: 15 ensayos por perfil. Diferencia policy menos clásico a concurrencia 8: +0.182 KV ops/s, IC 95% [−1.326, 1.308].','Migración: 5/5 recuperaciones con upgrade-first y 0/5 dentro de 12 s con early-strict. Son observaciones exploratorias.','Pooling con retraso: diferencia de ejecución de elección −323.58 ms. El intervalo de la diferencia de recuperación total incluye cero.','Validación histórica de seguridad y PQC: 142 pruebas aprobadas y 8 omisiones intencionales entre perfiles. Validación actual del evaluador: 9 pruebas unitarias aprobadas. No hubo nueva ejecución de las campañas.','Seguridad evaluada: establecimiento híbrido de claves RPC. Navegador, firmas de certificados y almacenamiento permanecen fuera de esa afirmación.']:para(b,t)
b.save(OUT/'Guia_Notas_y_Defensa_Raft_PQC.docx')
print('Saved DOCX',len(b.paragraphs),'paragraphs')
