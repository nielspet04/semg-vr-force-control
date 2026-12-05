# Zoeklogboek bij het sEMG-literatuuronderzoek

Zoekdatum 4 december 2026 UTC. De zoek- en citatieacties hieronder zijn daadwerkelijk uitgevoerd. Het zoekregister bewaart titels, identificatoren, posities en eventuele koppeling aan de uiteindelijke matrix. Eén werk kan in meerdere lijsten voorkomen. Een niet gekoppeld resultaat is geen gedocumenteerde uitsluiting na volledige lezing.

## Databanken en citatieketens

PubMed via ESearch en EFetch, titel-/abstractvelden, gesorteerd op relevantie en maximaal 45 resultaten per pagina. P4 is in twee pagina’s opgehaald. De 139 treffers in de vijf zoeksets tellen samen 127 unieke PMIDs. Crossref via query.bibliographic met bovengrens 2026-12-04 en 20 werkrecords per reeks. Crossref-totalen zijn schattingen van zoekresultaten en dienen niet als screeningaantallen. De eerste poging voor C1 retourneerde HTTP 429. De herhaling slaagde. OpenAlex gaf HTTP 429 bij een verkennende query `myoelectric force`. Europe PMC bereikte bij de verkennende query `myoelectric force` en het opvragen van PMC4035328 een timeout. De tekst is via PMC opgehaald.

Semantic Scholar Graph is gebruikt voor terugwaarts (references) en voorwaarts (citations) zoeken, doorgaans tot 100 verbindingen per opvraag. Voor de referenties van Zhang 2022 is tevens offset 100 opgehaald. Lege of ontbrekende API-velden bewijzen geen afwezigheid van referenties. De twee opvragen bij Berger 2021 kregen HTTP 404. Artikelen zijn via primaire pagina’s, auteurspdf’s, PMC, PubMed-auteursabstracts en de opgegeven Library-pdf gecontroleerd.

### Letterlijke zoekstrings en resultaten

**P1**

`(myoelectric[tiab] OR electromyograph*[tiab]) AND ("force control"[tiab] OR "force tracking"[tiab] OR "grip force"[tiab]) AND (practice[tiab] OR learning[tiab] OR training[tiab]) AND (feedback[tiab] OR virtual[tiab])`

Geregistreerde rijen: 19. API-antwoord of aantal: 19. [Herhaal de opvraag](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=45&sort=relevance&term=%28myoelectric%5Btiab%5D+OR+electromyograph%2A%5Btiab%5D%29+AND+%28%22force+control%22%5Btiab%5D+OR+%22force+tracking%22%5Btiab%5D+OR+%22grip+force%22%5Btiab%5D%29+AND+%28practice%5Btiab%5D+OR+learning%5Btiab%5D+OR+training%5Btiab%5D%29+AND+%28feedback%5Btiab%5D+OR+virtual%5Btiab%5D%29)

**P2**

`(electromyogra*[tiab] OR sEMG[tiab]) AND ("grip force"[tiab] OR "grasp force"[tiab]) AND (calibration[tiab] OR inter-day[tiab] OR intersession[tiab] OR fatigue[tiab] OR "electrode shift"[tiab])`

Geregistreerde rijen: 26. API-antwoord of aantal: 26. [Herhaal de opvraag](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=45&sort=relevance&term=%28electromyogra%2A%5Btiab%5D+OR+sEMG%5Btiab%5D%29+AND+%28%22grip+force%22%5Btiab%5D+OR+%22grasp+force%22%5Btiab%5D%29+AND+%28calibration%5Btiab%5D+OR+inter-day%5Btiab%5D+OR+intersession%5Btiab%5D+OR+fatigue%5Btiab%5D+OR+%22electrode+shift%22%5Btiab%5D%29)

**P3**

`(myoelectric[tiab] OR electromyogra*[tiab]) AND ("virtual reality"[tiab] OR "virtual environment"[tiab]) AND ("force control"[tiab] OR "force estimation"[tiab] OR "grip force"[tiab] OR "isometric force"[tiab])`

Geregistreerde rijen: 7. API-antwoord of aantal: 7. [Herhaal de opvraag](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=45&sort=relevance&term=%28myoelectric%5Btiab%5D+OR+electromyogra%2A%5Btiab%5D%29+AND+%28%22virtual+reality%22%5Btiab%5D+OR+%22virtual+environment%22%5Btiab%5D%29+AND+%28%22force+control%22%5Btiab%5D+OR+%22force+estimation%22%5Btiab%5D+OR+%22grip+force%22%5Btiab%5D+OR+%22isometric+force%22%5Btiab%5D%29)

**C1**

`electromyography virtual reality proportional grip force target acquisition visual feedback learning`

Geregistreerde rijen: 0. API-antwoord of aantal: HTTP Error 429: Too Many Requests. [Herhaal de opvraag](https://api.crossref.org/works?query.bibliographic=electromyography+virtual+reality+proportional+grip+force+target+acquisition+visual+feedback+learning&rows=20&filter=until-pub-date%3A2026-12-04&select=DOI%2Ctitle%2Cpublished)

**C2**

`electromyography continuous hand grip force estimation across sessions calibration dynamometer`

Geregistreerde rijen: 20. API-antwoord of aantal: 24980. [Herhaal de opvraag](https://api.crossref.org/works?query.bibliographic=electromyography+continuous+hand+grip+force+estimation+across+sessions+calibration+dynamometer&rows=20&filter=until-pub-date%3A2026-12-04&select=DOI%2Ctitle%2Cpublished)

**C3**

`virtual reality wrist electromyography target pinch force modulation feedback user study`

Geregistreerde rijen: 20. API-antwoord of aantal: 192450. [Herhaal de opvraag](https://api.crossref.org/works?query.bibliographic=virtual+reality+wrist+electromyography+target+pinch+force+modulation+feedback+user+study&rows=20&filter=until-pub-date%3A2026-12-04&select=DOI%2Ctitle%2Cpublished)

**C4**

`isometric force visual feedback acquisition retention transfer concurrent terminal feedback force production`

Geregistreerde rijen: 20. API-antwoord of aantal: 496179. [Herhaal de opvraag](https://api.crossref.org/works?query.bibliographic=isometric+force+visual+feedback+acquisition+retention+transfer+concurrent+terminal+feedback+force+production&rows=20&filter=until-pub-date%3A2026-12-04&select=DOI%2Ctitle%2Cpublished)

**C5**

`2025 2026 virtual reality electromyography grip force feedback training calibration force estimation`

Geregistreerde rijen: 20. API-antwoord of aantal: 1180072. [Herhaal de opvraag](https://api.crossref.org/works?query.bibliographic=2025+2026+virtual+reality+electromyography+grip+force+feedback+training+calibration+force+estimation&rows=20&filter=until-pub-date%3A2026-12-04&select=DOI%2Ctitle%2Cpublished)

**bouw-references**

`10.1371/journal.pone.0098301`

Geregistreerde rijen: 67. API-antwoord of aantal: 67. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1371/journal.pone.0098301/references?fields=title,year,externalIds&limit=100)

**bouw-citations**

`10.1371/journal.pone.0098301`

Geregistreerde rijen: 43. API-antwoord of aantal: 43. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1371/journal.pone.0098301/citations?fields=title,year,externalIds&limit=100)

**bicer-references**

`10.1109/TNSRE.2024.3372512`

Geregistreerde rijen: 46. API-antwoord of aantal: 46. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/TNSRE.2024.3372512/references?fields=title,year,externalIds&limit=100)

**bicer-citations**

`10.1109/TNSRE.2024.3372512`

Geregistreerde rijen: 8. API-antwoord of aantal: 8. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/TNSRE.2024.3372512/citations?fields=title,year,externalIds&limit=100)

**hashemi-references**

`10.1016/j.jelekin.2012.08.011`

Geregistreerde rijen: 0. API-antwoord of aantal: Geen datalijst teruggegeven. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.jelekin.2012.08.011/references?fields=title,year,externalIds&limit=100)

**hashemi-citations**

`10.1016/j.jelekin.2012.08.011`

Geregistreerde rijen: 54. API-antwoord of aantal: 54. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.jelekin.2012.08.011/citations?fields=title,year,externalIds&limit=100)

**zhang-references**

`ARXIV:2210.01225`

Geregistreerde rijen: 100. API-antwoord of aantal: 100. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/ARXIV:2210.01225/references?fields=title,year,externalIds&limit=100)

**zhang-citations**

`ARXIV:2210.01225`

Geregistreerde rijen: 45. API-antwoord of aantal: 45. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/ARXIV:2210.01225/citations?fields=title,year,externalIds&limit=100)

**berger-references**

`10.1152/jn.00356.2021`

Geregistreerde rijen: 0. API-antwoord of aantal: HTTP Error 404: Not Found. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1152/jn.00356.2021/references?fields=title,year,externalIds&limit=100)

**berger-citations**

`10.1152/jn.00356.2021`

Geregistreerde rijen: 0. API-antwoord of aantal: HTTP Error 404: Not Found. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1152/jn.00356.2021/citations?fields=title,year,externalIds&limit=100)

**baranski-references**

`10.1016/j.measurement.2024.114137`

Geregistreerde rijen: 0. API-antwoord of aantal: Geen datalijst teruggegeven. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.measurement.2024.114137/references?fields=title,year,externalIds&limit=100)

**baranski-citations**

`10.1016/j.measurement.2024.114137`

Geregistreerde rijen: 9. API-antwoord of aantal: 9. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.measurement.2024.114137/citations?fields=title,year,externalIds&limit=100)

**P4**

`(myocontrol[tiab] OR myosignal*[tiab] OR "myoelectric control"[tiab]) AND (practice[tiab] OR learning[tiab] OR transfer[tiab] OR retention[tiab]) AND (continuous[tiab] OR proportional[tiab] OR force[tiab])`

Geregistreerde rijen: 45. API-antwoord of aantal: 83. [Herhaal de opvraag](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=45&sort=relevance&term=%28myocontrol%5Btiab%5D+OR+myosignal%2A%5Btiab%5D+OR+%22myoelectric+control%22%5Btiab%5D%29+AND+%28practice%5Btiab%5D+OR+learning%5Btiab%5D+OR+transfer%5Btiab%5D+OR+retention%5Btiab%5D%29+AND+%28continuous%5Btiab%5D+OR+proportional%5Btiab%5D+OR+force%5Btiab%5D%29)

**P5**

`(electromyogra*[tiab] OR myoelectric[tiab]) AND (force[tiab] OR forces[tiab]) AND (calibration[tiab] OR recalibration[tiab]) AND ("force feedback"[tiab] OR dynamomet*[tiab] OR "measured force"[tiab]) AND (grip[tiab] OR hand[tiab] OR wrist[tiab] OR finger[tiab])`

Geregistreerde rijen: 4. API-antwoord of aantal: 4. [Herhaal de opvraag](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=45&sort=relevance&term=%28electromyogra%2A%5Btiab%5D+OR+myoelectric%5Btiab%5D%29+AND+%28force%5Btiab%5D+OR+forces%5Btiab%5D%29+AND+%28calibration%5Btiab%5D+OR+recalibration%5Btiab%5D%29+AND+%28%22force+feedback%22%5Btiab%5D+OR+dynamomet%2A%5Btiab%5D+OR+%22measured+force%22%5Btiab%5D%29+AND+%28grip%5Btiab%5D+OR+hand%5Btiab%5D+OR+wrist%5Btiab%5D+OR+finger%5Btiab%5D%29)

**ter-references**

`10.1371/journal.pone.0137161`

Geregistreerde rijen: 34. API-antwoord of aantal: 34. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1371/journal.pone.0137161/references?fields=title,year,externalIds&limit=100)

**ter-citations**

`10.1371/journal.pone.0137161`

Geregistreerde rijen: 36. API-antwoord of aantal: 36. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1371/journal.pone.0137161/citations?fields=title,year,externalIds&limit=100)

**forceSense-references**

`10.1109/ISMAR62088.2024.00060`

Geregistreerde rijen: 0. API-antwoord of aantal: Geen datalijst teruggegeven. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/ISMAR62088.2024.00060/references?fields=title,year,externalIds&limit=100)

**forceSense-citations**

`10.1109/ISMAR62088.2024.00060`

Geregistreerde rijen: 4. API-antwoord of aantal: 4. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/ISMAR62088.2024.00060/citations?fields=title,year,externalIds&limit=100)

**C1-herhaling**

`electromyography virtual reality proportional grip force target acquisition visual feedback learning`

Geregistreerde rijen: 20. API-antwoord of aantal: 214517. [Herhaal de opvraag](https://api.crossref.org/works?query.bibliographic=electromyography+virtual+reality+proportional+grip+force+target+acquisition+visual+feedback+learning&rows=20&filter=until-pub-date%3A2026-12-04&select=DOI%2Ctitle%2Cpublished)

**P4-vervolg**

`(myocontrol[tiab] OR myosignal*[tiab] OR "myoelectric control"[tiab]) AND (practice[tiab] OR learning[tiab] OR transfer[tiab] OR retention[tiab]) AND (continuous[tiab] OR proportional[tiab] OR force[tiab])`

Geregistreerde rijen: 38. API-antwoord of aantal: 83. [Herhaal de opvraag](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=45&sort=relevance&term=%28myocontrol%5Btiab%5D+OR+myosignal%2A%5Btiab%5D+OR+%22myoelectric+control%22%5Btiab%5D%29+AND+%28practice%5Btiab%5D+OR+learning%5Btiab%5D+OR+transfer%5Btiab%5D+OR+retention%5Btiab%5D%29+AND+%28continuous%5Btiab%5D+OR+proportional%5Btiab%5D+OR+force%5Btiab%5D%29&retstart=45)

**zhang-references-vervolg**

`ARXIV:2210.01225`

Geregistreerde rijen: 16. API-antwoord of aantal: 16. [Herhaal de opvraag](https://api.semanticscholar.org/graph/v1/paper/ARXIV:2210.01225/references?fields=title,year,externalIds&limit=100&offset=100)

## Aanvullende zoekopdrachten op het web

Gerichte zoekopdrachten voor primaire publicaties, citatieverificatie en ontbrekende thema’s. Webrangschikkingen zijn veranderlijk. De webopdrachten deelden geen vaste screeninggrens en tellen niet mee bij de indexaantallen.

- W01 · `myoelectric control force tracking target grip force visual feedback learning practice retention virtual myoelectric prosthesis force EMG interface`

- W02 · `myoelectric training virtual reality force control reaching maintaining target grip force EMG repeated sessions transfer feedback proportional grasp force`

- W03 · `surface EMG grip force estimation dynamometer inter session calibration subject specific electrode shift continuous grip force real time repeated calibration`

- W04 · `EMG force matching myoelectric biofeedback healthy isometric target amplitude force tracking learning visual feedback virtual grip`

- W05 · `continuous hand grip force estimation surface electromyography wristband dynamometer subject-specific calibration across days training data forearm grip force prediction calibration across subjects`

- W06 · `isometric myoelectric control force matching virtual reality healthy myoelectric interface visual feedback continuous grip force target EMG virtual hand force tracking learning HMD grip force no prosthesis`

- W07 · `EMG feedback improves grasping of compliant objects using a myoelectric prosthesis training feedforward force retention force feedback days EMG biofeedback Dosen`

- W08 · `surface EMG estimation grip force muscular fatigue force estimation hand dynamometer fatigue transient electromechanical delay forearm`

- W09 · `virtual reality continuous force input wrist surface EMG grip force target force matching task muscle activation isometric force feedback mid-air EMG HCI force exertion`

- W10 · `virtual reality EMG input continuous force control target acquisition virtual grip force force estimation midair pressure EMG Force Push isometric EMG hand force estimation VR interactions`

- W11 · `myoelectric control isometric force targets healthy visual cursor EMG control Berger d'Avella force control learning muscle synergy virtual surgery extended practice`

- W12 · `hand grip force estimation sEMG cross-day recalibration intersession electrode placement grip force generalizable subject-specific real-time dynamic calibration continuous regression supervised intersession`

- W13 · `"Force-Aware Interface" Zhang personalized calibration target force user study InterMimic GraspForce force prediction VR study participants forceboard`

- W14 · `surface electromyography grip force virtual reality finger force target matching sEMG force estimation virtual reality interaction force level target press Zhang related work user training hold`

- W15 · `force matching learning continuous visual feedback isometric force production retention concurrent feedback intermittent force motor learning Vander Linden Proteau force production`

- W16 · `surface electromyography normalization CEDE amplitude normalization consensus grip electromechanical delay isometric grip force synchronization`

- W17 · `"May the Force Be with You" finger force VR HMD participants gesture force deviation`

- W18 · `"Posture-Informed Muscular Force Learning" pressure personalized calibration users force sensor data`

- W19 · `"ForceCtrl" pinch force fatigue learning EMG target selection participants force target`

- W20 · `"Grip Force Control during Virtual Object Interaction" effect accuracy demands training force visual force feedback`

- W21 · `"Enhancing virtual reality experiences using EMG-based force prediction" Klaver Berx KU Leuven thesis pdf`

- W22 · `EMG-force calibration subject-specific generalizable within subject across subjects electrode shift multi-day grip force calibration days forearm regression grip force intersession study continuous force retraining`

- W23 · `time synchronization electromyography force transducer electromechanical delay isometric grip force time alignment hand simultaneous measurements Lab Streaming Layer timing validation`

- W24 · `cross validation hand force estimation myoelectric regression overlapping windows EMG data leakage trial segmentation electromyography adjacent samples`

- W25 · `EMG force estimation hand wrist calibration data duration subject specific calibration one degree of freedom Clancy efficiently training two DoF hand wrist EMG force models training contractions seconds MVC`

- W26 · `sEMG-Based Multi-DoF Finger Force Modeling for User-Tailored Wearable Prosthesis and Armband Applications calibration with force feedback force estimation participants few calibration contractions`

- W27 · `Towards hand grip force assessment by using EMG estimators participants force dynamometer quadratic individual calibration results force regression Barański full paper`

- W28 · `dynamic sEMG force estimation forearm hand grip user specific subject independent calibration force targets number trials across days Zhou transfer learning grip force calibration inter session handgrip`

- W29 · `Lab Streaming Layer for Synchronized Multimodal Recording timing synchronization time correction benchmark Kothe 2025`

- W30 · `The need to approximate the use-case in clinical machine learning Saeb subject wise record wise cross-validation repeated measurements`

- W31 · `EMG Biofeedback for online predictive control of grasping force in a myoelectric prosthesis force feedback direct target continuous tracking Dosen PMC`

- W32 · `"Virtual regression-based myoelectric hand-wrist" feedback actual force calibration no force targets force measurement online success calibration measured force alternative`

- W33 · `"Effectiveness of supplemental grasp-force feedback in the presence of vision" number subjects results Saunders Meek abstract`

- W34 · `Clinical and Experimental user training feedback physiological force targeted virtual myocontrol game transfer proportional no transfer serious game van Dijk task-oriented myoelectric force control transfer game arm hand`

- W35 · `("grip force" OR "grasp force") "myoelectric" "virtual" "training" force tracking transfer hold proportional serious game van Dijk task specificity transfer force control prosthesis on screen game feedback training`

- W36 · `electromyography force estimation augmented feedback virtual reality reach and hold target force user learning repeated sessions forearm grip force no prosthesis EMG VR exertion target grip intensity maintain`

- W37 · `online myoelectric visual feedback proportional control repeated days target hold virtual cursor isometric EMG fixed mapping motor learning Radhakrishnan Chase upper limb task transfer retention hand gripping`

- W38 · `2025 2026 "grip force" "virtual reality" sEMG target force visual feedback learning continuous "force" virtual reality forearm`

- W39 · `"Skill transfer of upper limb prosthesis control after training in a virtual reality environment" participants force results transfer`

- W40 · `"Learning an EMG Controlled Game: Task-Specific Adaptations and Transfer" game transfer results grasp force`

- W41 · `"Evaluation of Myoelectric Control Learning Using Multi-Session Game-Based Training" abstract days real time force`

- W42 · `"Evaluating effectiveness of a novel game-based training system" transradial myoprosthesis users grip force results`

- W43 · `site:proceedings.neurips.cc emg2pose Salter 2024 dataset benchmark hand pose`

- W44 · `"Overcoming Optical Hand Tracking Occlusion in VR" Storm Van Dooren Lars Vansweevelt KU Leuven`

## Selectie en extractie

Voorrang ging naar herhaalde menselijke oefening in continue myo-elektrische controle, het bereiken of aanhouden van proportionele kracht in VR en kalibratie met gemeten kracht. Vergelijkende studies, retentietests en fysiek onafhankelijke referenties kregen extra gewicht. Discrete gebaren, prothesen en algemene motoriek zijn alleen meegewogen voor een concrete ontwerpbeslissing. Houding, haptiek zonder krachtregeluitkomst, andere lichaamsdelen en puur algoritmische benchmarks zijn doorgaans niet geëxtraheerd. Nulresultaten zijn behouden. Per bron vermeldt de matrix de daadwerkelijk geraadpleegde tekst, uitkomsten en beperkingen.

Het onderzoek gebruikt één beoordelaar en een gerichte selectie. Titels zijn op relevantie beoordeeld en voor de geselecteerde bronnen zijn minimaal auteurstekst, metadata of de aangeduide historische projectbron gecontroleerd. Een exhaustieve screening van iedere bron uit alle kanalen is niet gemeten.
