from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
D=Document(); s=D.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.top_margin=s.bottom_margin=Mm(19);s.left_margin=s.right_margin=Mm(21)
for name,size in [('Normal',10.5),('Title',24),('Heading 1',17),('Heading 2',12)]:
 st=D.styles[name];st.font.name='Arial';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
 st.paragraph_format.space_after=Pt(7)
D.styles['Normal'].paragraph_format.line_spacing=1.08
for e in D.styles.element.xpath('.//w:pBdr'):e.getparent().remove(e)
D.core_properties.title='Research references and their use in the Raft PQC project';D.core_properties.author='Mauricio Villalobos'
def p(t): D.add_paragraph(t)
def h(t):D.add_heading(t,1)
def label(a,b):
 x=D.add_paragraph();x.add_run(a+' ').bold=True;x.add_run(b)
def link(title,url):
 x=D.add_paragraph();x.paragraph_format.space_after=Pt(5)
 a=OxmlElement('w:hyperlink');a.set(qn('r:id'),D.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True));r=OxmlElement('w:r');pr=OxmlElement('w:rPr');c=OxmlElement('w:color');c.set(qn('w:val'),'174D66');pr.append(c);r.append(pr);t=OxmlElement('w:t');t.text=title;a.append(r);r.append(t);x._p.append(a)
def page():D.add_page_break()
def paper(n,title,cite,summary,use,bound,evidence,url,access):
 D.add_heading(str(n)+'  '+title,1);p(cite)
 label('Main idea.',summary);label('What we used.',use);label('What we did not implement or establish.',bound);label('Project connection.',evidence);link('Read the reference',url);label('Source coverage.',access)
D.add_paragraph('Research references and their use in the Raft PQC project','Title')
p('Reference summary for the research director meeting • 16 November 2026')
p('The project combines an existing consensus algorithm with hybrid key establishment and evaluates the effect of cryptographic policy on service availability. The literature motivates the migration strategy and defines the security boundaries; the repository supplies the evidence for our implementation and experimental results.')
h('How the references contribute')
for a,b in [ ('Consensus foundation','Ongaro and Ousterhout explain leader election, replicated logs and majority agreement. This is the algorithmic foundation of the service.'),('Hybrid migration and protocol integration','Papers 1, 2 and 6 motivate combining classical and post-quantum mechanisms while considering compatibility and protocol integration.'),('Application context and comparison','Papers 3, 7 and 8 position the work alongside blockchain and network or industrial communication research. Their systems are not implemented here.'),('Authentication boundaries','Papers 4 and 5 show that hybrid signatures and certificate migration are distinct problems. Our hybrid key exchange does not make certificate authentication post-quantum.'),('Implementation references','NIST FIPS 203 and OpenSSL documentation explain the ML-KEM component and the configured TLS group. These are a standard and technical documentation, not research papers.')]:label(a+'.',b)
h('How to read this document')
p('Numbers 1–8 retain the numbering of the revised manuscript. Each entry separates the paper’s contribution from its documented role in this project. “Used” means the role supported by the manuscript and code; it does not imply that we copied an algorithm or reproduced the paper’s experiments.')
p('The direct implementation uses OpenSSL’s X25519MLKEM768 group, authenticated RPC and a transport policy. The literature does not supply our throughput or failover figures. Those come from the project’s own retained experiments.')
page()
paper(1,'Hybrid cryptography and agility','K. Ivanov, M. Nenova and G. Tsochev. “Hybrid Cryptography: A Framework for Post-Quantum Agility and Resilience.” WPMC, 2025. DOI 10.1109/WPMC67460.2025.11351237.',
'The manuscript uses this work to frame hybrid cryptography as a migration approach concerned with agility and resilience. The conference program confirms the paper title. A detailed account of its construction or evaluation is not established by the accessible primary material.',
'Conceptual motivation for treating migration as a change in operational policy and compatibility, rather than only replacing a cryptographic primitive. This is the role assigned to it in the introduction and related work.',
'We do not claim to implement its framework or reproduce its measurements. No specific algorithm or numerical result from this paper is used to justify our results.',
'PQC_IMPLEMENTATION.md; security/transport-policy.toml; benchmarks/migration.py.',
'https://doi.org/10.1109/WPMC67460.2025.11351237','Limited to the project’s documented use and the official WPMC program. The publisher page did not expose the paper text during verification.')
paper(2,'MIKA and minimal protocol changes','R. K. Zhao, N. H. Sultan, P. Yialeloglou, D. Liu, D. Liebowitz and J. Pieprzyk. “MIKA: A Minimalist Approach to Hybrid Key Exchange.” PST, 2024. DOI 10.1109/PST62714.2024.10788054.',
'MIKA proposes a generic hybrid model intended to reduce code changes and preserve simple protocol state machines. Its IKEv2 case study uses strongSwan. The authors also describe parallel execution of component protocols to reduce combined exchange time.',
'A design motivation for integrating cryptography at the transport boundary while keeping the application’s consensus responsibilities understandable. It provides related work for protocol integration and overhead measurement.',
'The prototype does not implement MIKA, IKEv2 or strongSwan. It uses a combined TLS key-establishment group. MIKA’s reported performance cannot be transferred to Raft.',
'security/transport.py; security/launcher.py; raft/raft_rpc.py. The mapping is architectural, not a claim of code reuse.',
'https://easychair.org/smart-program/PST2024/2024-08-30.html','Author abstract in the official PST 2024 program, session 7A; not a full-text replication review.')
page()
paper(3,'Hybrid cryptography in Plasma chains','K. Thanushree and U. Padmavathi. “Fortifying Plasma Chains: A Quantum-Resilient Approach Using Hybrid Cryptography.” ICITIIT, 2025. DOI 10.1109/ICITIIT64777.2025.11041151.',
'This is an application-oriented reference on hybrid cryptography in Plasma chains. The official conference schedule confirms the title and authors. The revised manuscript places it in blockchain operations; the available primary source does not establish enough detail to summarize its mechanisms or performance.',
'Application context: cryptographic migration must be evaluated against the requirements of the system using it. In our project those requirements include electing a leader and confirming replicated operations.',
'We do not implement Plasma chains, blockchain settlement or the paper’s cryptographic construction. Raft replication is not a reproduction of a Plasma-chain design.',
'Related work in the revised manuscript; contrast with the key-value service in raft/raft_rpc.py and the migration workload in benchmarks/migration.py.',
'https://doi.org/10.1109/ICITIIT64777.2025.11041151','Limited summary. Official ICITIIT 2025 schedule verified; publisher content was not accessible. Algorithm-level claims require the paper itself.')
paper(4,'Migrating public key infrastructure','N. Bindel, U. Herath, M. McKague and D. Stebila. “Transitioning to a Quantum-Resistant Public Key Infrastructure.” PQCrypto, 2017, pp. 384–405. DOI 10.1007/978-3-319-59879-6_22.',
'The paper studies hybrid signatures, unforgeability and non-separability, then examines backward-compatible migration in X.509, TLS and S/MIME. It also tests compatibility with larger hybrid certificates in existing software.',
'The distinction between protecting key establishment and migrating authentication. It supports our explicit statement that the current certificates remain classical, even where a TLS session negotiates a hybrid group.',
'We have not implemented the paper’s hybrid certificates or signature schemes. Mutual TLS authenticates peers, but its current certificate signatures do not establish post-quantum authentication.',
'AUTHENTICATION.md; security/auth.py; PQC_IMPLEMENTATION.md. This reference defines an important limit and a possible future PKI workstream.',
'https://www.douglas.stebila.ca/research/papers/PQCrypto-BHMS17/','Author publication page and full-version abstract verified; a full paper is linked there.')
page()
paper(5,'Security of hybrid signatures','J. Devevey, M. Guerreau and M. Roméas. “Compact, Efficient and Non-Separable Hybrid Signatures.” PQCrypto, 2026. DOI 10.1007/978-3-032-22698-3_5.',
'The authors introduce Hybrid EU-CMA to capture hybrid-signature security, including separability and recombination concerns. They propose Silithium, combining identification schemes underlying EC-Schnorr and ML-DSA, with a proof-of-concept OpenSSL implementation.',
'A precise boundary for our security claims: combining key-establishment mechanisms does not solve the separate problem of hybrid signatures. This is a related-work reference for future authentication research.',
'We do not implement Silithium, ML-DSA signatures or the paper’s security construction. Its formal guarantees cannot be claimed for our TLS integration or Raft implementation.',
'The authentication limitation in the revised manuscript and PQC_IMPLEMENTATION.md. No signature-migration experiment is reported in our benchmark campaigns.',
'https://pqshield.com/publications/compact-efficient-and-non-separable-hybrid-signatures/','Author-affiliated publication abstract verified. Summary is limited to that abstract, rather than a review of the proof.')
paper(6,'Adoption of hybrid key exchange','A. A. Giron. “Encouraging the Adoption of Post-Quantum Hybrid Key Exchange in Network Security.” SecureComm, 2021, pp. 363–371. DOI 10.1007/978-3-030-90022-9_18.',
'The work describes research on hybrid key-exchange design and adoption in widely used network protocols, including TLS 1.3. Its stated methodology covers a systematic review, protocol evaluation and security analysis.',
'Motivation for examining deployability and integration alongside cryptographic capability. Our project applies that concern to RPC communication and asks whether a migration still permits votes and replication acknowledgments.',
'The paper is not evidence that our deployment is secure or available. We do not claim to reproduce its systematic review or provide the formal security analysis it discusses.',
'security/transport.py; benchmarks/revised-results/REPORT.md; benchmarks/migration-results/REPORT.md. Our contribution is application-level measurement in a replicated service.',
'https://eudl.eu/pdf/10.1007/978-3-030-90022-9_18','Publisher-hosted paper abstract verified. The methodology is described as research aims, not treated as completed measurements for this project.')
page()
paper(7,'Combining classical cryptography PQC and QKD','C. Rubio García, A. Cano Aguilera, C. Stan, J. J. Vegas Olmos, S. Rommel and I. Tafur Monroy. “Enhanced Network Security Protocols for the Quantum Era: Combining Classical and Post-Quantum Cryptography, and Quantum Key Distribution.” IEEE JSAC 43(8), 2025, pp. 2765–2781. DOI 10.1109/JSAC.2025.3568011.',
'The work integrates classical cryptography, PQC and quantum key distribution into hybrid network-security protocols such as TLS and IPsec. It reports feasibility and evaluates performance and packet overhead in its own setting.',
'Network-security context for combining cryptographic assumptions and considering protocol integration. It also clarifies our narrower choice: software-based X25519 plus ML-KEM, without a QKD channel.',
'We do not implement triple-hybrid security, QKD hardware or the paper’s integration. Its overhead findings are not benchmark baselines for our local Raft workload.',
'PQC_IMPLEMENTATION.md; security/transport-policy.toml; the scope statement in the revised manuscript.',
'https://research.tue.nl/nl/publications/enhanced-network-security-protocols-for-the-quantum-era-combining/','Institutional publication record and abstract verified. No external performance numbers are imported into the project results.')
paper(8,'Hybrid TLS for industrial communication','W. Rohde, M. Perepechaenko and R. Kuang. “Quantum-Secure Autonomous Factories: Hybrid TLS 1.3 for Inter- and Intra-plant Communication.” Recent Advances in Communication Networks and Embedded Systems, 2024, pp. 159–169. DOI 10.1007/978-3-031-59619-3_14.',
'The chapter distinguishes conventional hybrid operation, which combines algorithms, from a proposed mode that negotiates between classical and quantum-safe alternatives. It discusses engineering challenges during migration when endpoints have different capabilities.',
'A useful comparison for migration compatibility and precise terminology. In our strict policy, the required group combines X25519 and ML-KEM; merely supporting or choosing between classical and post-quantum options is not the same guarantee.',
'We do not implement the proposed industrial mode or claim factory deployment. A successful classical fallback is not classified as a verified hybrid connection in our strict policy.',
'security/transport.py; security/claims.py; security/transport-policy.toml. These distinguish negotiated group, policy acceptance and evidence coverage.',
'https://link.springer.com/chapter/10.1007/978-3-031-59619-3_14','Publisher abstract verified. The full chapter is subscription content; detailed implementation claims are not inferred.')
page()
h('Additional foundations used in the presentation')
D.add_heading('Raft consensus',2)
p('D. Ongaro and J. Ousterhout. In Search of an Understandable Consensus Algorithm, 2014; extended version.')
label('Summary.','Raft organizes replicated-log consensus around leader election, log replication and safety constraints. Terms, majority voting and log freshness help nodes agree despite failures under the algorithm’s assumptions.')
label('What we used.','The leader, follower and candidate model; vote and replication RPCs; and majority-based progress. These concepts explain why rejecting necessary transport connections can remove the communication needed for progress without changing the configured membership.')
label('Boundary.','Using Raft does not prove that this implementation satisfies every property of the paper. The project has not established general linearizability, Byzantine fault tolerance or full crash-durability guarantees. See raft/raft_state.py, raft/raft_server.py and raft/raft_rpc.py.')
link('Read the extended Raft paper','https://raft.github.io/raft.pdf')
D.add_heading('ML KEM standard',2)
p('NIST. FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard, 2024.')
label('Summary and use.','FIPS 203 specifies ML-KEM, a mechanism for establishing a shared secret. ML-KEM-768 supplies the post-quantum component of the OpenSSL X25519MLKEM768 group selected by our transport configuration. The implementation delegates cryptography to the TLS library.')
label('Boundary.','ML-KEM is not a signature scheme. Citing FIPS 203 does not imply that the complete hybrid TLS protocol, the deployed module or the application is NIST-certified.')
link('Read FIPS 203','https://csrc.nist.gov/pubs/fips/203/final')
D.add_heading('OpenSSL implementation documentation',2)
label('Summary and use.','The OpenSSL 3.6 group configuration documentation describes supported groups and their configuration. It is the practical reference behind the configured hybrid group and negotiation behavior. PQC_IMPLEMENTATION.md also points to startup configuration and the pinned CPython TLS implementation.')
label('Boundary.','Configuration is not evidence of negotiation. The project separately inspects observed handshakes and checks policy before operations; private callback dependencies remain an implementation limitation.')
link('Read OpenSSL group configuration','https://docs.openssl.org/3.6/man3/SSL_CTX_set1_curves/')
page()
h('What belongs to this project')
p('The defensible contribution is the integration and evaluation of hybrid RPC transport in a replicated key-value service: authenticated roles, policy enforcement, negotiation evidence and controlled migration experiments. The work studies how cryptographic compatibility affects the communication needed for a quorum. It does not introduce a new cryptographic primitive or a new consensus algorithm.')
D.add_heading('Where our evidence comes from',2)
for a,b in [('Implementation','PQC_IMPLEMENTATION.md; AUTHENTICATION.md; security/transport.py; security/claims.py; security/transport-policy.toml; raft/raft_rpc.py.'),('Performance measurements','benchmarks/revised-results/REPORT.md and CONFIDENCE_INTERVALS.md, with retained raw trials. These support our throughput observations and uncertainty.'),('Migration and recovery','benchmarks/migration-results/REPORT.md and per-trial JSON. These support the comparison between upgrading capability first and enforcing strict policy too early.'),('Pending evaluation','RESULTS_SUMMARY.md and benchmarks/EVALUATION.md distinguish implemented evaluation tooling from campaigns that have not produced results. Literature cannot fill this empirical gap.')]:label(a+'.',b)
D.add_heading('A concise explanation for the director',2)
p('“We use Raft as the consensus foundation and established hybrid cryptography through OpenSSL. The papers motivate migration compatibility, protocol integration and the distinction between key exchange and authentication. Our own work makes those concerns observable in a replicated service and measures how policy changes affect progress and recovery. We have not implemented the signature schemes, QKD channels or blockchain systems described in the related work.”')
D.addHeading=None
D.add_heading('Bibliography corrections to carry forward',2)
p('Reference 8 in the existing manuscript names the wrong containing book. The publisher identifies Recent Advances in Communication Networks and Embedded Systems, pp. 159–169; this document uses that title. Reference 1 labels WPMC as a Wireless and Microwave Technology Conference; the official event is the International Symposium on Wireless Personal Multimedia Communications. Verify final publisher metadata before the manuscript is submitted. The manuscript files were not changed.')
D.add_heading('Traceability and source coverage',2)
p('The project-use mapping follows the introduction and related-work section of manuscript_output/A01644972_Manuscript_IEEE_Revised_Draft.docx, checked against the implementation references above. Paths are relative to /Users/mauriciovillalobos/Research/quantum/raft. External links identify the sources used for each summary; abstracts are not presented as full-text reviews.')
link('Official WPMC 2025 session program','https://wpmc-2025.tu-sofia.bg/wp-content/uploads/2025/10/articles_sessions_WPMC_2025_short.pdf')
link('Official ICITIIT 2025 presentation schedule',"https://icitiit25.iiitkottayam.ac.in/img/ICITIIT%2725_Paper_presentation_schedule.pdf")
# Plain page number footer
f=s.footer.paragraphs[0];f.alignment=2
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');f._p.append(field)
D.save('reference_summary/Research_References_and_Project_Use.docx')
