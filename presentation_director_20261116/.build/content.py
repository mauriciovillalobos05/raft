import json
from pathlib import Path
OUT=Path(__file__).parent
sources={
'R1':'PQC_IMPLEMENTATION.md; security/transport-policy.toml; security/transport.py; security/claims.py; security/launcher.py',
'R2':'AUTHENTICATION.md; raft/raft_rpc.py; security/auth.py; security/wire.py; raft/raft_websocket_manager.py',
'R3':'benchmarks/revised-results/REPORT.md; CONFIDENCE_INTERVALS.md; confidence-intervals.json; manifest.json; 45 archivos de ensayos',
'R4':'benchmarks/migration-results/REPORT.md; manifest.json; 40 archivos de ensayos; benchmarks/migration.py',
'R5':'benchmarks/migration-results/rollout-upgrade-first-1.json; rollout-early-strict-1.json',
'R6':'RESULTS_SUMMARY.md; benchmarks/EVALUATION.md; benchmarks/evaluation.py; evaluation_timer.py; evaluation_report.py; migration-results-n5/PREDICTIONS.md; evaluation-blocked-*/REPORT.md',
'R7':'benchmarks/test-results/results.json; benchmark_tests/test_evaluation.py. Revisión local del 16 de noviembre de 2026: 9 pruebas unitarias aprobadas.',
'F1':'Ongaro y Ousterhout (2014). In Search of an Understandable Consensus Algorithm. https://raft.github.io/raft.pdf',
'F2':'NIST (2024). FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard. https://csrc.nist.gov/pubs/fips/203/final',
'F3':'OpenSSL 3.6. SSL_CONF_cmd y SSL_CTX_set1_curves. https://docs.openssl.org/3.6/man3/SSL_CONF_cmd/ y https://docs.openssl.org/3.6/man3/SSL_CTX_set1_curves/'
}
slides=[]
def slide(title,idea,simple,rigor,explain,implementation,question,answer,avoid,refs):
 slides.append(dict(title=title,idea=idea,simple=simple,rigor=rigor,explain=explain,implementation=implementation,question=question,answer=answer,avoid=avoid,refs=refs))
slide('Migración poscuántica en Raft',
'El avance central es integrar una política de transporte verificable y medir su relación con la continuidad del servicio.',
'Un sistema replicado necesita que sus réplicas puedan hablar entre sí. Cambiar la criptografía puede impedir esa comunicación aun cuando los procesos sigan encendidos.',
'El proyecto estudia establecimiento híbrido de claves en RPC autenticadas y disponibilidad de un almacén clave-valor basado en Raft. La política condiciona la comunicación de votos y replicación, sin modificar las reglas de selección del líder.',
'Abrir con la tensión entre protección y continuidad. Presentar el prototipo, las campañas completadas de tres nodos y la extensión experimental pendiente. La contribución que se defiende es de integración y evaluación, no una nueva primitiva criptográfica.',
'Python, RPyC y TLS 1.3 sostienen el transporte. El perfil policy exige X25519MLKEM768 en las clases RPC que llevan valores. Los resultados mostrados provienen de artefactos conservados del repositorio.',
'¿Cuál es exactamente su aportación?',
'Una política por flujo vinculada a identidades autenticadas, comprobación de negociación en ambos extremos y evaluación reproducible de rendimiento y migración. Su novedad comparativa frente a la literatura aún requiere una revisión sistemática.',
'No afirmar que se inventó un algoritmo de consenso, que todo el sistema es poscuántico o que está listo para producción.', ['R1','R3','R4','F1'])
slide('La protección del canal también condiciona el quórum',
'La mayoría debe poder comunicarse bajo una política compatible.',
'De tres nodos, normalmente hacen falta dos para avanzar. Si uno de los dos supervivientes rechaza la conexión del otro, tener dos procesos vivos no basta.',
'Con membresía fija, q = floor(N/2) + 1. Para un conjunto M mutuamente compatible y conectado, con f fallos dentro de él, M − f ≥ q expresa una condición de factibilidad. No garantiza una latencia ni sustituye las condiciones de actualidad del log y temporización.',
'La motivación es incorporar mecanismos de establecimiento de claves diseñados para resistir adversarios cuánticos sin perder de vista la disponibilidad. Formular la pregunta: qué costo observado introduce la política y qué secuencia conserva la capacidad de confirmar operaciones.',
'La política se impone antes del despacho de RPC. Un fallo de negociación o rechazo de clase restringe las conexiones que Raft puede utilizar para votar y replicar.',
'¿Esta condición es un nuevo teorema de Raft?',
'No. Es una aplicación operativa del requisito de mayoría a un subconjunto que conserva conectividad compatible. Se usa para diseñar intervenciones y predicciones comprobables.',
'No confundir quórum con número de máquinas encendidas, ni presentar M − f ≥ q como condición suficiente universal.', ['R1','R4','R6','F1','F2'])
slide('La política protege las RPC que transportan valores',
'La frontera híbrida está en el transporte RPC y deja excepciones explícitas.',
'El cliente directo habla con el clúster. El navegador pasa por una puerta de entrada. Dentro del clúster, el líder replica hacia sus pares.',
'Las clases client-node, gateway-node y node-peer requieren intercambio híbrido en policy. El listener RPC compartido deriva la clase de la identidad del certificado. El contexto del navegador usa X25519 clásico. HTTPS/WSS ofrece protección de transporte clásica en esta versión.',
'Recorrer el diagrama desde las entradas hacia los nodos. Explicar que la interfaz de operador muestra metadatos y que la API HTTP de KV corresponde al rol cliente. El diagrama representa rutas posibles hacia el líder, no escrituras directas indistintas en cualquier réplica.',
'websocket_server.py expone FastAPI y WSS. KVClient descubre el líder y reintenta escrituras. raft_rpc.py construye comandos KV permitidos. La telemetría excluye claves, valores y comandos. El frontend usa React.',
'¿El navegador también queda protegido con criptografía poscuántica?',
'No en este prototipo. La ruta HTTP completa queda como partial por su primer tramo clásico, aunque las conexiones RPC posteriores cumplan la política híbrida.',
'No llamar híbrida a toda la ruta web. No dibujar reenvío automático de comandos entre seguidores y líder como funcionalidad existente.', ['R1','R2'])
slide('La negociación se comprueba antes de ejecutar una RPC',
'Configurar un grupo criptográfico no equivale a demostrar que se utilizó.',
'El sistema identifica quién se conecta, comprueba qué criptografía negoció y aplica sus permisos antes de ejecutar la operación.',
'TLS 1.3 utiliza X25519MLKEM768 para el establecimiento híbrido de claves. mTLS valida certificados en ambos extremos. RBAC limita métodos según el rol. Las firmas de certificados siguen siendo clásicas. ML-KEM es un mecanismo de encapsulación de claves, no una firma digital.',
'Distinguir establecimiento de claves, autenticación y autorización. Explicar que hybrid-verified requiere evidencia emparejada de los extremos, cobertura de la topología y ventana declaradas, y ausencia de anomalías relevantes.',
'launcher configura OpenSSL antes de importar TLS. transport.py interpreta el ServerHello final mediante _msg_callback y rechaza evidencia inválida. claims.py correlaciona observaciones. NODE_METHODS contiene solo voto y health check, que transporta AppendEntries. CLIENT_METHODS contiene operaciones KV y descubrimiento.',
'¿Qué sucede si solo se negocia X25519 clásico?',
'Una clase obligatoria se rechaza antes de enviar comandos de aplicación, aunque el handshake TLS haya terminado. hybrid-preferred puede permitir fallback. policy no lo usa automáticamente para recuperar disponibilidad.',
'No equiparar mTLS a autenticación poscuántica ni hybrid-verified a una auditoría criptográfica o certificación FIPS.', ['R1','R2','F2','F3'])
slide('La evaluación separa capacidad y recuperación',
'Las campañas contestan preguntas diferentes y sus tiempos no son intercambiables.',
'Una prueba mide cuánto trabajo termina el sistema estable. La otra provoca cambios y comprueba cuándo vuelve a terminar trabajo correcto.',
'Línea base: 15 ensayos por perfil, tres perfiles, orden aleatorizado, concurrencias 1 y 8, 1 KiB por escritura, 5 s de calentamiento y 30 s de medición. Migración y enlaces: 5 bloques de ocho configuraciones. Unidad de remuestreo: ensayo de configuración, con diferencias emparejadas por bloque.',
'Explicar la transacción: escribir, esperar confirmación por mayoría y leer el valor para verificarlo. Cada transacción cuenta como dos operaciones KV. Indicar que los intervalos bootstrap al 95% describen variación entre ensayos del mismo entorno.',
'Los controladores esperan 10 ms en la línea base y 100 ms entre rondas completadas en migración. La campaña de migración usa procesos separados en un host. El controlador conoce al líder mediante snapshots, por lo que no incluye el descubrimiento de un cliente de producción.',
'¿Son 93 mil observaciones independientes para el intervalo?',
'No. Son transacciones anidadas en ensayos. Los intervalos remuestrean ensayos, no todas las transacciones como si fueran independientes. Esto evita inflar artificialmente el tamaño de muestra.',
'No comparar directamente las latencias entre campañas ni confundir el p95 promedio por ensayo con un percentil global agrupado.', ['R3','R4'])
slide('El rendimiento no muestra una ventaja concluyente',
'La diferencia observada entre policy y clásico es pequeña y su intervalo incluye cero.',
'Los promedios son cercanos, pero la incertidumbre no permite afirmar que uno gane ni que sean equivalentes.',
'A concurrencia 8, policy menos classical = +0.182 operaciones KV/s, IC 95% bootstrap [−1.326, 1.308], con 15 pares de ensayos. La no significación no demuestra equivalencia. Esta exigiría un margen práctico predefinido y un diseño con potencia adecuada.',
'Leer primero el intervalo pareado y después los promedios por perfil. Las barras muestran medias y la tabla sus intervalos. Destacar que se completaron 93 141 transacciones, equivalentes a 186 282 operaciones KV, sin errores de carga en esta campaña.',
'revised_statistics.py calcula 10 000 remuestras deterministas. El manifiesto conserva semilla 20261105, orden, versión del entorno y hashes de medición. No mezclar estas cifras con la línea base anterior archivada.',
'¿Puede concluir que la seguridad híbrida no cuesta rendimiento?',
'No. Solo que esta carga y este entorno no ofrecen evidencia concluyente de una diferencia en el contraste presentado. Los costos de negociación, CPU y bytes requieren sus propias métricas, y otras cargas pueden comportarse distinto.',
'No decir costo cero, rendimiento idéntico ni superioridad de policy por el signo positivo del promedio.', ['R3'])
slide('Actualizar capacidad primero conservó la recuperación',
'La secuencia de despliegue determina qué mayoría sobrevive a la caída del líder.',
'Si C aprende a negociar híbrido antes de exigirlo, B y C pueden seguir comunicándose cuando A sale. Si C permanece clásico, esa pareja no puede formar la mayoría compatible.',
'upgrade-first reinicia C en hybrid-preferred y después B, C y A en policy, esperando cinco transacciones verificadas tras cada etapa. early-strict cambia B y A a policy con C clásico. Luego se termina el líder. Se observaron 5/5 recuperaciones y 0/5 dentro de 12 s, respectivamente.',
'Recorrer los dos diagramas de supervivientes. Recalcar que las cuentas describen cinco ensayos por estrategia. No son probabilidades garantizadas. En early-strict se actualizó C después de la ventana para reparar el servicio.',
'El experimento original solicita SIGTERM. Los mayores intervalos entre commits de toda la secuencia promedian 7.188 s y 17.804 s. Esos intervalos incluyen reinicios y reparación, y no son el tiempo medio de recuperación tras una única caída.',
'¿Cinco de cinco significa disponibilidad del 100%?',
'No. Es un resultado exploratorio bajo un escenario y una muestra pequeños. Se necesita ampliar repeticiones, topologías y fallos. La compatibilidad conservada permite progreso, pero las elecciones aún interrumpen commits.',
'No convertir el límite de 12 s en una latencia observada. No describir los ensayos como pérdida eléctrica o tolerancia bizantina.', ['R4','F1'])
slide('Reutilizar conexiones acortó la ejecución de elección',
'Un componente más rápido no demuestra recuperación total más rápida.',
'Conservar la conexión ahorra trabajo al pedir votos, pero el sistema también tarda en detectar que falta el líder.',
'Con retraso B–C, ejecución media de elección: fresh 510.25 ms, pooled 186.67 ms. Diferencia pareada pooled − fresh = −323.58 ms, IC 95% [−330.99, −312.92]. La recuperación hasta commit tuvo diferencia +792.70 ms, IC [−706.27, 2317.31]. Este último intervalo cruza cero.',
'Explicar por qué se muestran dos resultados. El primer intervalo respalda una reducción del componente medido. El segundo no respalda una mejora total. La detección nativa aleatoria de 5–10 s puede dominar el tiempo de recuperación.',
'El adaptador pooled precalienta y conserva conexiones autenticadas solo en el benchmark. fresh sigue siendo el valor predeterminado de la aplicación. El relay añade 10 ms por fragmento reenviado en B–C. RequestVote incluye el heartbeat inmediato de liderazgo.',
'¿La diferencia se debe únicamente al handshake TLS?',
'No se aisló causalmente solo TLS. La reutilización evita parte de la preparación de conexión y modifica la ejecución de RPC. Temporizadores, planificación y fase del último heartbeat influyen en el total.',
'No presentar pooling como optimización ya desplegada ni describir el relay como pérdida real de paquetes IP.', ['R4','R6'])
slide('Una traza real muestra qué significa recuperar servicio',
'La recuperación exige una nueva transacción confirmada y una lectura correcta.',
'Ver un líder nuevo es una señal intermedia. El servicio se considera recuperado cuando vuelve a hacer trabajo verificable.',
'En upgrade-first, ensayo 1, A era líder en término 2. Tras solicitar su terminación, el controlador observó líder a 6.486 s y commit verificado a 6.664 s. El snapshot de recuperación muestra B líder, C seguidor, término 3 y commit_index 35 en ambos.',
'Presentar esta diapositiva como demostración basada en una traza registrada, no como ejecución en vivo. Seguir la línea temporal y los índices. Contrastar con early-strict del mismo bloque: sin recuperación en 12 s, B y C candidatos y commits 18 y 12.',
'Los JSON conservan fallos, transacciones, snapshots y negociación. En el snapshot favorable, las observaciones de B y C reportan X25519MLKEM768. Los contadores son observaciones por extremo, no cantidades de conexiones únicas. Son ejemplos ilustrativos, no medias.',
'¿Cero discrepancias demuestra consistencia linealizable?',
'No. Las comprobaciones verifican las lecturas y un valor histórico bajo estas pruebas. read_kv consulta la base local y no implementa un protocolo ReadIndex explícito. No se ha realizado una prueba general de linealizabilidad bajo particiones concurrentes.',
'No confundir índice de commit con tiempo. No afirmar que una captura valida todo el historial ni presentar esta traza seleccionada como resumen estadístico.', ['R5','R2','R4'])
slide('La extensión a cinco nodos está preparada y sin medir',
'El nuevo evaluador es un avance de implementación con validación experimental pendiente.',
'Ya existe el instrumental para la siguiente prueba, pero todavía no existen sus mediciones.',
'El evaluador añade N=5 con mayoría 3, temporizadores fijos por nodo y bloque derivados con SHA-256, separación de detección, elección y commit, y conservación de censura y errores. Esto difiere del temporizador nativo aleatorio por reinicio de la campaña N=3.',
'Distinguir tres estados: prototipo y campañas N=3 medidos; evaluador nuevo implementado con pruebas unitarias; campañas nuevas pendientes. Los intentos del 10 de noviembre se detuvieron por restricciones de sockets y por no poder registrar el archivo de predicciones en Git.',
'Las nueve pruebas unitarias del evaluador se volvieron a ejecutar el 16 de noviembre y aprobaron. No prueban comunicación de cinco procesos. Las carpetas evaluation-blocked contienen manifiestos incompletos y cero ensayos. Los valores de timeout son candidatos, no una selección validada.',
'¿Qué resultados tiene con cinco nodos?',
'Ninguno todavía. Hay cuatro brazos definidos y predicciones condicionadas al quórum compatible. Deben registrarse antes de ejecutar, pasar smoke y elegir parámetros con el piloto.',
'No presentar cero ensayos como cero fallos, ni extrapolar 5/5 a cinco nodos. Tampoco ocultar que la verificación de integración sigue pendiente.', ['R6','R7'])
slide('La evidencia es local y la protección tiene fronteras',
'Los límites actuales delimitan qué conclusiones son defendibles.',
'El prototipo permite estudiar decisiones de migración en un entorno controlado. Aún falta saber cómo se comporta en despliegues distribuidos reales.',
'Validez externa limitada por un host, tamaño fijo de valor, pocas repeticiones de migración y relay por fragmentos. Validez de medida limitada por controladores especiales, detección de 5–10 s y descubrimiento del líder mediante snapshots. No hay prueba general de linealizabilidad ni de recuperación ante pérdida de energía.',
'Reconocer los límites con su siguiente comprobación concreta. El navegador y los certificados siguen clásicos. La dependencia privada _msg_callback requiere runtime fijado. La activación de policy se orquesta por reinicios y aún no forma parte del estado replicado.',
'Los cambios de credenciales necesitan reinicio, la sesión HTTP reside en memoria de un proceso y el bootstrap es de desarrollo. Son tareas de endurecimiento antes de producción, además de la experimentación.',
'¿Es viable llevarlo a producción?',
'El prototipo muestra viabilidad de integración en el entorno evaluado. La aptitud operativa requiere una campaña multihost, análisis de consistencia y persistencia, ciclo de vida de credenciales y revisión del mecanismo de evidencia.',
'No decir inmune a ataques cuánticos, listo para producción, sin pérdida de datos garantizada o cumplimiento normativo certificado.', ['R1','R2','R3','R4','R6'])
slide('La siguiente etapa debe validar generalización y operación',
'El siguiente hito es una campaña ejecutada y defendible, con criterios definidos antes de medir.',
'Primero hay que comprobar que el nuevo experimento funciona, después medirlo y finalmente probarlo fuera del host local.',
'Secuencia propuesta: registrar predicciones N=5, ejecutar smoke, evaluar dos ajustes temporales en el piloto y elegir solo uno que cumpla el criterio documentado. Después ejecutar 15 bloques de enlaces y 10 bloques por brazo N=5, conservando errores y resultados censurados.',
'Cerrar con el valor esperado: aportar evidencia para planificar migraciones de servicios replicados que transportan información sensible. Presentar este impacto como aplicación potencial. La próxima revisión debe discutir datos y desacuerdos con las predicciones, no solo un promedio favorable.',
'El piloto exige recuperación, ventanas estables e historial correcto en las 18 celdas por ajuste. Si ninguno califica, se investiga sin seleccionar uno por conveniencia. Más adelante se propone una campaña multihost y evaluar activación coordinada de política.',
'¿Qué necesita para el siguiente hito?',
'Un entorno que permita sockets locales y registrar predicciones en Git, seguido de capacidad para varios hosts. Propongo acordar la prioridad entre generalización experimental y endurecimiento operativo. No hay un plazo medido de las nuevas campañas.',
'No prometer fechas, estabilidad de temporizadores o impacto empresarial que todavía no se han medido.', ['R6','R1'])
slide('Respaldo documental y fuentes de la investigación',
'Cada resultado se puede vincular con un informe, código o archivo crudo.',
'Las cifras están guardadas junto con la forma de producirlas. Esto permite revisar qué significan y de dónde salen.',
'Los manifiestos completos de noviembre 5 conservan orden, semilla y hashes de funciones de medición. La evidencia posterior de noviembre 10 marca campañas incompletas. Las referencias científicas respaldan conceptos, no validan por sí solas la implementación.',
'Usar esta diapositiva como respaldo durante preguntas. Referir R3 para capacidad, R4 para migración y pooling, R5 para la traza y R6 para trabajo pendiente. F1 fundamenta consenso, F2 ML-KEM y F3 la configuración de grupos.',
'El repositorio tiene cambios de trabajo no consolidados. Para reproducir exactamente una campaña histórica deben conservarse sus artefactos y verificarse hashes. No atribuir automáticamente resultados anteriores a toda la versión actual.',
'¿Se puede reproducir todo con el código actual?',
'Los procedimientos y artefactos están disponibles, pero hay cambios posteriores y restricciones de ejecución documentadas. Se debe fijar la revisión, comprobar dependencias y usar directorios nuevos. El éxito histórico no sustituye una repetición actual.',
'No llamar certificación a pruebas de regresión ni afirmar una reproducción nueva de las campañas en esta preparación.', ['R1','R2','R3','R4','R5','R6','R7','F1','F2','F3'])

concepts=[
('Consenso Raft','En sencillo, varias réplicas acuerdan un historial de operaciones. Técnicamente, Raft organiza elección, replicación y reglas de seguridad mediante términos e índices.','El proyecto conserva el algoritmo de elección y añade controles a sus comunicaciones. No incorpora tolerancia a nodos bizantinos.','F1, R2'),
('Quórum y membresía fija','El quórum es una mayoría de la configuración completa: q = floor(N/2) + 1. No se reduce porque haya nodos caídos.','Las campañas realizadas requieren 2 de 3. El diseño pendiente N=5 requiere 3 de 5.','F1, R4, R6'),
('Seguridad y progreso del consenso','Seguridad significa evitar decisiones incompatibles. Progreso significa poder continuar bajo condiciones adecuadas. Una interrupción puede preservar seguridad y perder progreso.','Los rechazos de transporte pueden impedir avances. Las comprobaciones de lectura realizadas no constituyen una prueba formal de todas las propiedades de Raft.','F1, R4'),
('Conjunto compatible','Es el grupo de nodos que mantiene conexiones mutuamente aceptables. Con f fallos dentro de un conjunto M conectado, M − f ≥ q expresa factibilidad de mayoría.','La comparación upgrade-first y early-strict muestra por qué importa qué nodos sobreviven, además de cuántos.','R4, R6'),
('Criptografía poscuántica e intercambio híbrido','La criptografía poscuántica busca resistir adversarios con capacidad cuántica. Un esquema híbrido combina un componente clásico y uno poscuántico en el establecimiento de claves.','X25519MLKEM768 es el grupo medido. No se implementa una primitiva nueva ni se demuestra seguridad criptográfica original.','F2, F3, R1'),
('KEM y ML-KEM-768','Un KEM permite establecer un secreto compartido mediante generación, encapsulación y desencapsulación. ML-KEM se fundamenta en problemas de retículas modulares.','El secreto participa en el establecimiento de claves TLS. ML-KEM no firma certificados ni cifra por sí solo cada operación KV.','F2, R1'),
('TLS 1.3 y negociación','El handshake acuerda parámetros y establece claves. El grupo de intercambio y la suite de cifrado son elementos distintos.','Se interpreta el ServerHello final y se distingue de HelloRetryRequest. Ofrecer un grupo híbrido no prueba haberlo negociado.','R1, F3'),
('mTLS e identidad','TLS mutuo autentica a cliente y servidor con certificados. La identidad se valida además frente a huellas configuradas.','Cada nodo y cliente tiene rol y credenciales propios. Las firmas siguen siendo clásicas, incluso cuando el intercambio de claves es híbrido.','R2'),
('Autorización por rol y mínimo privilegio','Autenticar responde quién es el interlocutor. Autorizar determina qué operaciones puede realizar. Lo no permitido explícitamente se rechaza.','Los nodos solo invocan voto y health check con replicación. Clientes usan KV. Operadores ven telemetría. read_log y append_log_entries crudo no están expuestos.','R2'),
('Clases de flujo y fail closed','Una política por flujo decide qué protección exige cada tipo de conexión. Fail closed rechaza operaciones cuando no puede demostrar que cumplen la condición.','policy exige híbrido en RPC con valores. hybrid-preferred permite retroceso clásico. La clase deriva del certificado y no de una etiqueta elegida por el llamador.','R1'),
('Evidencia emparejada y hybrid-verified','Dos registros coincidentes permiten comprobar la negociación en los extremos de una conexión. Una afirmación de ruta requiere cobertura de los enlaces declarados.','Se correlaciona por un identificador derivado del ServerHello y se conservan metadatos. La etiqueta no abarca navegador clásico, firmas o almacenamiento.','R1'),
('Transacción verificada e índice de commit','En el experimento, una transacción escribe, espera commit por mayoría y lee el valor correcto. commit_index señala hasta dónde llega el prefijo confirmado observado.','Se cuentan dos operaciones KV por transacción. La lectura local sin ReadIndex no permite reclamar linealizabilidad general bajo particiones.','R2, R3, R4'),
('Latencia de recuperación y sus componentes','Detectar una ausencia, elegir líder y completar trabajo son eventos diferentes. Un líder nuevo puede aparecer antes de que el servicio confirme operaciones.','La campaña N=3 mide fallo a líder, fallo a commit y ejecución de elección. El evaluador nuevo añade descomposición explícita y todavía no aporta mediciones.','R4, R6'),
('Diseño por bloques e intervalos bootstrap','El bloque empareja condiciones comparables. Bootstrap remuestrea ensayos para estimar variación del estadístico. Un IC que incluye cero no prueba equivalencia.','Se usan 15 ensayos por perfil para capacidad y 5 bloques exploratorios para migración. Diez mil remuestras no son diez mil experimentos.','R3, R4'),
('Censura y validez experimental','Una observación está censurada si termina antes de conocer el evento. Un error de infraestructura no equivale a una recuperación fallida del sistema.','0/5 dentro de 12 s no es una recuperación de 12 s. Los intentos bloqueados N=5 no son ensayos. El relay por fragmentos tampoco representa pérdida IP.','R4, R6')]
questions=[
('¿Qué aporta más allá de activar TLS híbrido?','La integración aplica requisitos por flujo a identidades autenticadas, impide ejecutar RPC de clases obligatorias sobre negociación clásica y exige evidencia emparejada para las afirmaciones de ruta. Además, relaciona el orden de migración con commits verificados. Es una aportación de sistema y evaluación. La prioridad científica siguiente es situarla frente a trabajos previos sin reclamar novedad absoluta.','R1, R4'),
('¿Modificó Raft o su prueba de seguridad?','No se presenta una modificación de las reglas de elección. El transporte filtra qué intercambios pueden llegar a los handlers. En los experimentos se usa un controlador de replicación especial, por lo que tampoco se afirma que las mediciones correspondan sin cambios al bucle de producción. No hay una nueva prueba formal de seguridad.','R1, R4'),
('¿Por qué puede fallar un clúster con mayoría de procesos vivos?','La mayoría relevante necesita comunicación compatible. En early-strict, A y B usan policy y C sigue clásico. Tras perder A queda B estricto y C clásico. Son dos procesos, pero no dos miembros capaces de intercambiar las RPC necesarias. Actualizar C restablece esa factibilidad.','R4, R5'),
('¿La autenticación también es poscuántica?','No. X25519MLKEM768 protege el establecimiento de claves evaluado. Los certificados mantienen firmas clásicas. Browser HTTPS/WSS y datos almacenados quedan fuera de la afirmación híbrida. Esta distinción evita presentar una propiedad parcial como seguridad poscuántica integral.','R1, R2'),
('¿Qué demuestra realmente hybrid-verified?','Es una clasificación de evidencia de transporte para una membresía, topología y ventana declaradas. Requiere observaciones emparejadas y coherentes de enlaces obligatorios, sin anomalías relevantes. No certifica ausencia de vulnerabilidades, corrección de todo Raft ni inmunidad a un endpoint comprometido.','R1'),
('¿Por qué usar 15 ensayos y solo 5 en migración?','La línea base amplía repetición y aleatoriza para describir variación del rendimiento. La migración sigue siendo exploratoria, con cinco bloques y mayor complejidad por escenario. No se realizó un cálculo de potencia que convierta esas cantidades en universales. La extensión propone 15 bloques de enlaces y 10 por brazo N=5, aún sin ejecutar.','R3, R4, R6'),
('¿Un intervalo que cruza cero demuestra que el costo es despreciable?','No. Indica que este contraste no separa concluyentemente una diferencia de cero. Para demostrar equivalencia habría que definir previamente un margen relevante y un análisis apropiado. También deben medirse costos de negociación, CPU y volumen de tráfico por separado.','R3'),
('¿Los intervalos aprovechan todas las transacciones como muestras?','Las transacciones se usan para obtener métricas dentro de cada ensayo, pero el remuestreo opera sobre ensayos. Las diferencias comparan perfiles dentro del mismo bloque. Tratar cada solicitud correlacionada como una réplica independiente produciría intervalos artificialmente estrechos.','R3'),
('¿Por qué pooling no redujo concluyentemente la recuperación total?','La ejecución de elección es solo parte del proceso. La campaña utiliza detección nativa aleatoria de 5–10 s, que puede dominar el total. Con retraso, el intervalo de la diferencia total incluye cero. El nuevo evaluador comparte sorteos por nodo y bloque para reducir ese factor, pero su validación experimental está pendiente.','R4, R6'),
('¿Su simulación representa una red real con pérdida de paquetes?','No. El relay entrega bytes TLS opacos con retraso por fragmento y, en una condición, pausas sembradas. No modela pérdida IP ni congestión TCP. Sirve para una comparación controlada sobre el enlace B–C. La generalización requiere pruebas multihost y emulación de red mejor caracterizada.','R4'),
('¿La lectura correcta prueba linealizabilidad y durabilidad?','No. La carga confirma mayoría y verifica lecturas del líder, además de un valor histórico. read_kv consulta almacenamiento local sin un protocolo ReadIndex explícito. Faltan pruebas de consistencia concurrente bajo particiones y de persistencia ante fallos abruptos o pérdida eléctrica. Es una limitación sustantiva que debe reconocerse.','R2, R4'),
('¿El resultado 0/5 contradice que los 40 escenarios pasaron?','No. El escenario early-strict esperaba ausencia de recuperación en la ventana y posterior reparación. passed indica que se observó el comportamiento esperado del escenario, no que todo escenario recuperara servicio. Hay fallos de intentos conservados, incluyendo NO_LEADER, conexiones rechazadas y timeouts de commit.','R4'),
('¿Qué puede mostrar hoy de cinco nodos?','El diseño de cuatro brazos, credenciales y comprobaciones de mayoría, control temporal y análisis de censura. Nueve pruebas unitarias del evaluador aprobaron en la revisión actual. Los intentos previos terminaron antes de ejecutar ensayos. No hay tasas, intervalos ni duración observada de un smoke N=5.','R6, R7'),
('¿Qué impide afirmar que está listo para producción?','Un único host, carga limitada, observabilidad dependiente de un callback privado, ciclo de credenciales con reinicios y sesiones locales, navegador y firmas clásicos, ausencia de activación replicada de política y falta de pruebas generales de consistencia y durabilidad. Cada límite tiene una tarea de validación o ingeniería asociada.','R1, R2, R4, R6'),
('¿Cómo decidirá si la siguiente etapa fue exitosa?','Antes de medir, registrar predicciones, fijar entorno y criterios del piloto. Exigir smoke real, estabilidad finita documentada y campañas completas con errores retenidos. Contrastar cada brazo N=5 con su predicción, investigar discrepancias y publicar intervalos con sus límites. El éxito metodológico incluye reportar resultados desfavorables.','R6')]

pitch5='''Un cambio de seguridad puede dejar fuera de servicio a un sistema que todavía tiene suficientes máquinas encendidas. Esa es la pregunta operativa que guía mi investigación: cómo incorporar transporte híbrido poscuántico en un sistema replicado sin perder de vista las condiciones que le permiten seguir confirmando operaciones.

Trabajo con un almacén clave-valor basado en Raft. Su funcionamiento depende de que una mayoría de réplicas pueda comunicarse para elegir líder y replicar operaciones. Cuando introducimos una política criptográfica obligatoria, esa comunicación también depende de la compatibilidad entre nodos. Por eso, evaluar solo cuánto tarda un intercambio de claves resulta insuficiente para decidir cómo migrar el servicio.

La motivación tecnológica es preparar el establecimiento de claves para el escenario poscuántico. Utilizo X25519MLKEM768, que combina un componente clásico con ML-KEM. La pregunta científica está en la interacción entre esa protección, el costo observable del transporte y la disponibilidad durante una transición. El proyecto aprovecha mecanismos criptográficos existentes y estudia su integración en un sistema distribuido concreto.

Hasta ahora implementé RPC con autenticación mutua y permisos por rol. La política exige negociación híbrida en los enlaces que transportan valores y comprueba lo negociado antes de ejecutar una operación. También registra evidencia en ambos extremos. Esto permite distinguir entre haber configurado un algoritmo y haber observado que las conexiones requeridas realmente lo utilizaron. La frontera es explícita: el navegador, las firmas de certificados y el almacenamiento no forman parte de la protección poscuántica evaluada.

La evaluación tiene dos partes. Para rendimiento, comparé tres perfiles con quince ensayos por perfil, orden aleatorizado y una carga que escribe, espera confirmación por mayoría y verifica una lectura. La campaña completó más de noventa y tres mil transacciones sin errores de carga. Con ocho operaciones concurrentes, la diferencia de rendimiento entre la política híbrida y el perfil clásico fue de aproximadamente cero punto dieciocho operaciones clave-valor por segundo. El intervalo de confianza incluye cero. Por tanto, no afirmo que la política sea más rápida ni que su costo sea nulo. La conclusión está acotada a esa carga y ese entorno.

El resultado más claro aparece al migrar el clúster. Comparé actualizar primero la capacidad criptográfica de los nodos con exigir la política mientras uno seguía limitado al perfil clásico. Después detuve al líder. En la primera estrategia observé recuperación en cinco de cinco ensayos. En la segunda no observé recuperación en ninguno de los cinco durante doce segundos. La explicación es que los supervivientes ya no podían formar una mayoría compatible. Esto aporta evidencia para planificar el orden de despliegue, aunque cinco ensayos no constituyen una garantía de disponibilidad.

También estudié la reutilización de conexiones bajo retraso. Disminuyó la ejecución de la elección, pero no obtuve evidencia concluyente de una reducción del tiempo total hasta una nueva operación confirmada. La detección del fallo y otros factores siguen pesando. Esa distinción motivó el siguiente avance: un evaluador con temporizadores comparables y experimentos de cinco nodos. Su código y sus pruebas unitarias están preparados, pero las campañas quedaron bloqueadas antes de ejecutarse. Todavía no hay resultados de cinco nodos.

El siguiente paso es registrar las predicciones, validar el evaluador en ejecución real y completar esas campañas antes de pasar a varios hosts. También falta estudiar consistencia bajo particiones, persistencia y operación de credenciales. El impacto esperado es aportar criterios medibles para migrar servicios replicados que manejan información sensible. Hoy puedo defender un prototipo funcional, evidencia reproducible y límites identificados. Quiero que la siguiente etapa convierta esa base en una evaluación más general y útil para decisiones de despliegue.'''
pitch2='''Un sistema replicado puede conservar suficientes máquinas encendidas y aun así dejar de confirmar operaciones cuando sus nodos ya no aceptan la misma política criptográfica. Mi investigación estudia cómo incorporar transporte híbrido poscuántico en Raft y qué implica esa transición para el rendimiento y la continuidad del servicio.

Desarrollé un prototipo clave-valor con RPC autenticadas, permisos por rol y una política que exige intercambio híbrido en los enlaces con valores. Además, verifico la negociación en ambos extremos. El alcance es preciso: el establecimiento de claves RPC combina X25519 y ML-KEM, mientras que el navegador y las firmas de certificados siguen siendo clásicos.

La campaña de rendimiento incluyó quince ensayos por perfil. La diferencia entre la política híbrida y el perfil clásico tiene un intervalo de confianza que incluye cero, por lo que no afirmo superioridad ni equivalencia. En la migración, actualizar primero la capacidad criptográfica permitió recuperar el servicio tras detener al líder en cinco de cinco ensayos. Exigir la política con un nodo todavía clásico produjo cero recuperaciones en cinco ensayos dentro de doce segundos. El hallazgo es que el orden de despliegue debe conservar una mayoría compatible.

La evidencia proviene de un solo host y aún es exploratoria. El evaluador de cinco nodos ya está implementado y tiene pruebas unitarias, pero sus campañas no se han ejecutado. Mi siguiente hito es validarlo, completar las mediciones y extender el estudio a varios hosts. La aportación esperada es una base experimental para planificar migraciones criptográficas de servicios replicados, con criterios de disponibilidad y límites verificables.'''

weaknesses=[
('Generalización','Un solo host y una carga de 1 KiB limitan la extrapolación.','Presentar los resultados como evaluación local. Proponer varios hosts, más cargas y documentación de recursos y ruido.'),
('Muestra exploratoria','Cinco bloques no respaldan una garantía operativa.','Conservar las proporciones observadas y sus condiciones. Ampliar repeticiones con estimandos y criterios definidos previamente.'),
('Consistencia y persistencia','Las lecturas y el historial comprobados no constituyen una prueba de linealizabilidad o durabilidad ante pérdida eléctrica.','Explicar qué se verificó exactamente y proponer una campaña separada de particiones, concurrencia y persistencia.'),
('Operación y dependencia técnica','El callback privado, la rotación por reinicios y las sesiones de gateway locales requieren endurecimiento.','Defenderlos como decisiones de prototipo. Evaluar una interfaz de observación estable y un ciclo de credenciales antes de producción.'),
('Campaña pendiente','Los nuevos ensayos no corrieron por bloqueos del entorno y el registro de predicciones.','Mostrar código y pruebas unitarias como avance de implementación. Mantener resultados experimentales como pendientes.'),
('Originalidad científica','La integración no demuestra por sí sola novedad frente a toda la literatura.','Precisar las aportaciones y completar una comparación sistemática antes de reclamar prioridad o superioridad.')]

for i,s in enumerate(slides,1):
 s['number']=i
 labels=[('Idea que debe recordar',s['idea']),('Explicación sencilla',s['simple']),('Fundamento técnico',s['rigor']),('Qué explicar verbalmente',s['explain']),('Implementación que debo conocer',s['implementation']),('Pregunta probable',s['question']),('Respuesta sugerida',s['answer']),('Afirmaciones que debo evitar',s['avoid']),('Fuentes','\n'.join(k+': '+sources[k] for k in s['refs']))]
 s['notes']='\n\n'.join(a+'\n'+b for a,b in labels)
content=dict(slides=slides,concepts=concepts,questions=questions,pitch5=pitch5,pitch2=pitch2,weaknesses=weaknesses,sources=sources)
(OUT/'content.json').write_text(json.dumps(content,ensure_ascii=False,indent=2))
print('Slides',len(slides),'pitch words',len(pitch5.split()),len(pitch2.split()))
