"""Reviewed, static Priority 5 translations for the fictional explainer.

This module deliberately contains presentation prose only.  It has no route,
file-selection, database, preview, or browser-execution behaviour.
"""

from html import escape

SYNTHETIC_EVIDENCE_CATALOGUE = {
    "ga": {
        "S-01": "Fill ar An Taifead a Thuiscint",
        "S-02": "Sampla oibrithe ficseanúil — ní taifead, doiciméad, cás, duine, institiúid ná foilseachán CDE iarbhír é",
        "S-03": "Sampla ficseanúil: ábhar taifeadta a léamh",
        "S-04": "Úsáideann an leathanach seo ábhar cruthaithe, neamhíogair chun a léiriú conas is féidir codanna éagsúla de thaifead a léamh le chéile. Ní dhéanann sé cur síos ar eachtra ná ar eagraíocht fhíor. Ní bhíonn sé i gcuardach, i dtaifid, i ndoiciméid, i gcartlanna ná i gcomhaireamh foilseachán CDE.",
        "S-05": "Cad chuige an sampla seo",
        "S-06": "Is féidir le CDE ábhar taifeadta agus a chomhthéacs a dhéanamh níos fusa le scrúdú. Ní chinneann sé cad atá fíor, ní réitíonn sé díospóid ná ní shuíonn sé dliteanas dlíthiúil. Léiríonn an sampla thíos conas is féidir le léitheoir an fhoinse, an ráiteas, an freagra, seicheamh na n-imeachtaí agus na ceisteanna atá fágtha a choinneáil ar leithligh.",
        "S-07": "An cás ficseanúil",
        "S-08": "Iarrann rannpháirtí Samplach ar fhoireann seirbhíse Fhicseanúil dáta seisiúin eolais phoiblí fhicseanúil. Is chun míniú amháin atá an t-ábhar thíos cruthaithe. Ní comhfhreagras, fianaise ná taifead é faoi dhuine ná institiúid fhíor ar bith.",
        "S-09": "Achoimre léiritheach ar thaifead",
        "S-10": "Is bealach struchtúrtha é Canonical Record chun ábhar taifeadta agus comhthéacs a thabhairt le chéile. Is féidir leis cabhrú le léitheoir a fheiceáil cad a dúradh, cén bunábhar atá ar fáil, cad a tharla níos déanaí agus cad atá fós éiginnte. Ní fíorasc é.",
        "S-11": "Ceist léiritheach: / Ar cuireadh dáta ar fáil don seisiún eolais fhicseanúil?",
        "S-12": "Stádas léiritheach: / Tá iarratas agus freagra sa sampla. Níl ábhar ann a dheimhníonn ar cuireadh dáta ar fáil níos déanaí.",
        "S-13": "Ábhar léiritheach agus caidrimh",
        "S-14": "Ráiteas léiritheach ón rannpháirtí / Deir an rannpháirtí Samplach gur iarr siad dáta seisiúin. / Is dearbhú curtha i leith é seo: taifeadann sé an méid a deir an rannpháirtí. Ní conclúid bhunaithe é, ann féin.",
        "S-15": "Nóta foinse léiritheach / Taifeadann nóta ficseanúil gur rinneadh iarratas. / Is féidir le foinse cabhrú le léitheoir a thuiscint cá as ar tháinig faisnéis thaifeadta. Ní chruthaíonn a láithreacht go bhfuil gach ráiteas a bhaineann léi fíor, agus ní chruthódh a heaspa nach ndearnadh iarratas ar bith.",
        "S-16": "Freagra institiúideach léiritheach / Deir an fhoireann seirbhíse Fhicseanúil go seiceálfaidh sí dáta. / Freagra institiúideach taifeadta é seo. Ní gá gur comhaontú é le cuntas an rannpháirtí, admháil, conclúid ná cruthúnas gur tharla gníomh níos déanaí.",
        "S-17": "Croineolaíocht agus bunús léiritheach",
        "S-18": "Níos luaithe — iarratas taifeadta / tá ráiteas an rannpháirtí agus an nóta foinse san áireamh sa sampla ficseanúil seo.",
        "S-19": "Níos déanaí — freagra taifeadta / tá freagra na foirne seirbhíse ficseanúla san áireamh sa sampla ficseanúil seo.",
        "S-20": "Faisnéis ina dhiaidh sin — gan a bheith san áireamh / níl ábhar níos déanaí sa sampla faoi ar cuireadh dáta ar fáil.",
        "S-21": "Cuidíonn croineolaíocht le léitheoir seicheamh a fheiceáil agus cuidíonn bunús le léitheoir fiafraí cá as ar tháinig ráiteas. Ní chruthaíonn ceachtar acu gur chúis le himeacht amháin imeacht eile. Ní chruthaíonn imeacht níos déanaí, ach oiread, go huathoibríoch cad a tharla níos luaithe.",
        "S-22": "Cinntí, gníomh agus cur i bhfeidhm / Níl aon chinneadh sa sampla seo. Má tá cinneadh i dtaifead, ba cheart don léitheoir a mheas cé a rinne é, an t-údarás faoinar ghníomhaigh siad, cad a chinn siad, na cúiseanna a tugadh agus cad nár chinn siad. / Ní cruthúnas ar chur i bhfeidhm é cinneadh, moladh, gealltanas ná tuairisc ar ghníomh. Teastaíonn a bhunábhar tacaíochta féin ón gcur i bhfeidhm. Nuair atá an t-ábhar sin ar iarraidh nó neamhiomlán, ba cheart don taifead é sin a rá.",
        "S-23": "Cad atá fós gan réiteach nó anaithnid / Ní chuimsíonn an sampla ficseanúil seo freagra níos déanaí, cinneadh, fianaise ar chur i bhfeidhm ná fianaise gur tharla an seisiún ficseanúil. Tá siad sin anaithnid nó fós gan réiteach sa sampla seo.",
        "S-24": "Ní shuíonn easpa faisnéise ón sampla seo, ann féin, nár tharla eachtra. Ní chiallaíonn sé ach nach bhfuil an t-ábhar san áireamh anseo. Níor cheart do léitheoir an bhearna a líonadh le toimhde.",
        "S-25": "Cad is brí le foilsiú / Cuireann foilsiú ábhar ar fáil don phobal faoi na socruithe foilsithe is infheidhme. Ní bhailíochtaíonn sé ráiteas ann féin, ní shuíonn sé go bhfuil éileamh fíor, ní fhormhuiníonn sé seasamh institiúideach, ní bhunaíonn sé údaras, ní chruthaíonn sé stádas dlíthiúil ná ní léiríonn sé go bhfuil ábhar réitithe. / Ní cheadaíonn infhaighteacht phoiblí, ach oiread, úsáid ná próiseáil gan srian ar gach cuid den ábhar go huathoibríoch.",
        "S-26": "Meabhrúchán deiridh / Sampla teagaisc ficseanúil a bhí anseo. Ní taifead, doiciméad, institiúid, duine ná foilseachán CDE iarbhír é. Ní féidir leis fíricí a shuíomh faoi dhuine ar bith. Fill ar An Taifead a Thuiscint chun an treoir ghinearálta a léamh.",
        "S-27": "Fill ar An Taifead a Thuiscint",
    },
    "fr": {
        "S-01": "Retour à Comprendre le dossier",
        "S-02": "Exemple fictif élaboré — il ne s’agit pas d’un véritable dossier, document, cas, personne, institution ou publication de CDE",
        "S-03": "Un exemple fictif : lire des éléments consignés",
        "S-04": "Cette page utilise des éléments inventés et non sensibles pour montrer comment différentes parties d’un dossier peuvent être lues ensemble. Elle ne décrit pas un événement ou une organisation réels. Elle n’apparaît pas dans les recherches, dossiers, documents, archives ou décomptes de publications de CDE.",
        "S-05": "À quoi sert cet exemple",
        "S-06": "CDE peut faciliter l’examen des éléments consignés et de leur contexte. Il ne décide pas de ce qui est vrai, ne règle pas un différend et n’établit pas de responsabilité juridique. L’exemple ci-dessous montre comment le lecteur peut distinguer la source, l’affirmation, la réponse, la succession des événements et les questions restantes.",
        "S-07": "La situation fictive",
        "S-08": "Un participant fictif demande à une équipe de service fictive la date d’une séance fictive d’information publique. Les éléments ci-dessous sont inventés à seule fin d’explication. Ils ne constituent ni une correspondance, ni des éléments de preuve, ni un dossier concernant une personne ou une institution réelle.",
        "S-09": "Résumé illustratif d’un dossier",
        "S-10": "Un Canonical Record est une manière structurée de rassembler des éléments consignés et leur contexte. Il peut aider le lecteur à voir ce qui a été dit, quels documents sources sont disponibles, ce qui s’est produit ensuite et ce qui demeure incertain. Ce n’est pas un verdict.",
        "S-11": "Question illustrative : / Une date a-t-elle été fournie pour la séance d’information fictive ?",
        "S-12": "Statut illustratif : / L’exemple contient une demande et une réponse. Il ne contient aucun élément confirmant qu’une date a ensuite été fournie.",
        "S-13": "Éléments et relations illustratifs",
        "S-14": "Déclaration illustrative du participant / Le participant fictif indique avoir demandé une date de séance. / Il s’agit d’une affirmation attribuée : elle consigne ce que dit le participant. Elle ne constitue pas, à elle seule, une constatation établie.",
        "S-15": "Note de source illustrative / Une note fictive consigne qu’une demande a été formulée. / Une source peut aider le lecteur à comprendre l’origine d’une information consignée. Sa présence ne prouve pas que chaque déclaration associée est vraie, et son absence ne prouverait pas qu’aucune demande n’a été faite.",
        "S-16": "Réponse institutionnelle illustrative / L’équipe de service fictive indique qu’elle vérifiera s’il existe une date. / Il s’agit d’une réponse institutionnelle consignée. Elle ne vaut pas nécessairement accord avec le récit du participant, aveu, constatation ou preuve qu’une action ultérieure a eu lieu.",
        "S-17": "Chronologie et provenance illustratives",
        "S-18": "Plus tôt — demande consignée / la déclaration du participant et la note de source sont incluses dans cet exemple fictif.",
        "S-19": "Plus tard — réponse consignée / la réponse de l’équipe de service fictive est incluse dans cet exemple fictif.",
        "S-20": "Informations ultérieures — non incluses / l’exemple ne contient aucun élément ultérieur indiquant si une date a été fournie.",
        "S-21": "La chronologie aide le lecteur à voir la séquence et la provenance l’aide à demander d’où vient une déclaration. Ni l’une ni l’autre ne prouve qu’un événement a causé un autre événement. Un événement ultérieur ne prouve pas non plus automatiquement ce qui s’est passé auparavant.",
        "S-22": "Décisions, action et mise en œuvre / Cet exemple ne contient aucune décision. Si un dossier contient une décision, le lecteur doit examiner qui l’a prise, l’autorité au titre de laquelle cette personne a agi, ce qui a été décidé, les motifs donnés et ce qui n’a pas été décidé. / Une décision, recommandation, promesse ou déclaration d’action ne prouve pas la mise en œuvre. La mise en œuvre exige ses propres éléments d’appui. Lorsque ces éléments sont manquants ou incomplets, le dossier doit l’indiquer.",
        "S-23": "Ce qui demeure en suspens ou inconnu / Cet exemple fictif ne contient ni réponse ultérieure, ni décision, ni élément de mise en œuvre, ni élément indiquant que la séance fictive a eu lieu. Ces éléments sont inconnus ou restent en suspens dans cet exemple.",
        "S-24": "L’absence d’information dans cet exemple n’établit pas, à elle seule, qu’un événement n’a pas eu lieu. Elle signifie seulement que l’élément n’est pas inclus ici. Le lecteur ne doit pas combler cette lacune par une supposition.",
        "S-25": "Ce que signifie la publication / La publication rend les éléments accessibles au public selon les modalités de publication applicables. Elle ne valide pas, à elle seule, une déclaration, n’établit pas qu’une affirmation est vraie, n’approuve pas une position institutionnelle, n’établit pas la paternité, ne prouve pas un statut juridique et ne montre pas qu’une affaire est réglée. / L’accès public ne permet pas non plus automatiquement l’utilisation ou le traitement sans restriction de chaque partie des éléments.",
        "S-26": "Rappel final / Il s’agissait d’un exemple pédagogique fictif. Ce n’est pas un véritable dossier, document, institution, personne ou publication de CDE. Il ne peut établir de faits concernant qui que ce soit. Retournez à Comprendre le dossier pour lire les orientations générales.",
        "S-27": "Retour à Comprendre le dossier",
    },
    "de": {
        "S-01": "Zurück zu Die Aufzeichnung verstehen",
        "S-02": "Fiktives ausgearbeitetes Beispiel — keine tatsächliche CDE-Aufzeichnung, kein Dokument, Fall, keine Person, Institution oder Veröffentlichung",
        "S-03": "Ein fiktives Beispiel: aufgezeichnetes Material lesen",
        "S-04": "Diese Seite verwendet erfundenes, nicht sensibles Material, um zu zeigen, wie verschiedene Teile einer Aufzeichnung zusammen gelesen werden können. Sie beschreibt kein tatsächliches Ereignis und keine tatsächliche Organisation. Sie erscheint nicht in CDE-Suche, Aufzeichnungen, Dokumenten, Archiven oder Veröffentlichungszählungen.",
        "S-05": "Wozu dieses Beispiel dient",
        "S-06": "CDE kann die Prüfung aufgezeichneten Materials und seines Kontexts erleichtern. Es entscheidet nicht, was wahr ist, löst keinen Streit und stellt keine rechtliche Haftung fest. Das folgende Beispiel zeigt, wie Quelle, Aussage, Antwort, Ereignisfolge und verbleibende Fragen unterschieden werden können.",
        "S-07": "Die fiktive Situation",
        "S-08": "Eine fiktive teilnehmende Person bittet ein fiktives Serviceteam um das Datum einer fiktiven öffentlichen Informationsveranstaltung. Das folgende Material ist nur zur Erläuterung erfunden. Es ist keine Korrespondenz, kein Beweismittel und keine Aufzeichnung über eine tatsächliche Person oder Institution.",
        "S-09": "Eine beispielhafte Zusammenfassung einer Aufzeichnung",
        "S-10": "Ein Canonical Record ist eine strukturierte Weise, aufgezeichnetes Material und Kontext zusammenzuführen. Er kann helfen zu erkennen, was gesagt wurde, welches Quellmaterial verfügbar ist, was später geschah und was unsicher bleibt. Er ist kein Urteil.",
        "S-11": "Beispielhafte Frage: / Wurde ein Datum für die fiktive Informationsveranstaltung mitgeteilt?",
        "S-12": "Beispielhafter Status: / Das Beispiel enthält eine Anfrage und eine Antwort. Es enthält kein Material, das bestätigt, ob später ein Datum mitgeteilt wurde.",
        "S-13": "Beispielhaftes Material und Beziehungen",
        "S-14": "Beispielhafte Aussage der teilnehmenden Person / Die beispielhafte teilnehmende Person sagt, sie habe nach einem Veranstaltungsdatum gefragt. / Dies ist eine zugeschriebene Behauptung: Sie hält fest, was die Person sagt. Sie ist für sich genommen keine festgestellte Erkenntnis.",
        "S-15": "Beispielhafte Quellennotiz / Eine fiktive Notiz hält fest, dass eine Anfrage gestellt wurde. / Eine Quelle kann helfen zu verstehen, woher aufgezeichnete Informationen stammen. Ihre Anwesenheit beweist nicht, dass jede damit verbundene Aussage wahr ist, und ihre Abwesenheit würde nicht beweisen, dass keine Anfrage gestellt wurde.",
        "S-16": "Beispielhafte institutionelle Antwort / Das fiktive Serviceteam sagt, es werde nach einem Datum suchen. / Dies ist eine aufgezeichnete institutionelle Antwort. Sie bedeutet nicht notwendigerweise Zustimmung zum Bericht der teilnehmenden Person, ein Eingeständnis, eine Feststellung oder einen Beweis für eine spätere Handlung.",
        "S-17": "Beispielhafte Chronologie und Herkunft",
        "S-18": "Früher — Anfrage aufgezeichnet / die Aussage der teilnehmenden Person und die Quellennotiz sind in diesem fiktiven Beispiel enthalten.",
        "S-19": "Später — Antwort aufgezeichnet / die Antwort des fiktiven Serviceteams ist in diesem fiktiven Beispiel enthalten.",
        "S-20": "Spätere Informationen — nicht enthalten / das Beispiel enthält kein späteres Material darüber, ob ein Datum mitgeteilt wurde.",
        "S-21": "Chronologie hilft, die Reihenfolge zu erkennen, und Herkunft hilft zu fragen, woher eine Aussage stammt. Keines von beidem beweist, dass ein Ereignis ein anderes verursacht hat. Ein späteres Ereignis beweist auch nicht automatisch, was früher geschah.",
        "S-22": "Entscheidungen, Handlungen und Umsetzung / Dieses Beispiel enthält keine Entscheidung. Enthält eine Aufzeichnung eine Entscheidung, sollte betrachtet werden, wer sie getroffen hat, unter welcher Autorität diese Person handelte, was entschieden wurde, welche Gründe genannt wurden und was nicht entschieden wurde. / Eine Entscheidung, Empfehlung, Zusage oder Handlungsmeldung ist kein Beweis für die Umsetzung. Umsetzung benötigt eigenes unterstützendes Material. Fehlt dieses oder ist es unvollständig, sollte die Aufzeichnung dies sagen.",
        "S-23": "Was offen oder unbekannt bleibt / Dieses fiktive Beispiel enthält keine spätere Antwort, Entscheidung, Umsetzungsbelege oder Belege dafür, dass die fiktive Veranstaltung stattfand. Diese Punkte sind in diesem Beispiel unbekannt oder offen.",
        "S-24": "Das Fehlen von Informationen in diesem Beispiel stellt für sich genommen nicht fest, dass ein Ereignis nicht stattgefunden hat. Es bedeutet nur, dass das Material hier nicht enthalten ist. Eine lesende Person sollte die Lücke nicht mit einer Annahme füllen.",
        "S-25": "Was Veröffentlichung bedeutet / Veröffentlichung macht Material nach den geltenden Veröffentlichungsregelungen öffentlich verfügbar. Sie validiert für sich genommen keine Aussage, stellt nicht fest, dass eine Behauptung wahr ist, billigt keine institutionelle Position, begründet keine Urheberschaft, beweist keinen rechtlichen Status und zeigt nicht, dass eine Angelegenheit gelöst ist. / Öffentliche Verfügbarkeit erlaubt außerdem nicht automatisch die uneingeschränkte Nutzung oder Verarbeitung jedes Teils des Materials.",
        "S-26": "Abschließende Erinnerung / Dies war ein fiktives Lehrbeispiel. Es ist keine tatsächliche CDE-Aufzeichnung, kein Dokument, keine Institution, Person oder Veröffentlichung. Es kann keine Tatsachen über irgendjemanden feststellen. Kehren Sie zu Die Aufzeichnung verstehen zurück, um die allgemeine Anleitung zu lesen.",
        "S-27": "Zurück zu Die Aufzeichnung verstehen",
    },
    # S-06 and S-08 were absent from the preserved compact row.  They were
    # prepared against the fixed English source under the authorised
    # model-assisted review boundary; the remaining Spanish units stay off-route.
    "es": {
        "S-01": "Volver a Comprender el registro",
        "S-02": "Ejemplo elaborado ficticio — no es un registro, documento, caso, persona, institución ni publicación reales de CDE",
        "S-03": "Un ejemplo ficticio: cómo leer material registrado",
        "S-04": "Esta página utiliza material inventado y no sensible para mostrar cómo pueden leerse conjuntamente distintas partes de un registro. No describe un hecho ni una organización reales. No aparece en las búsquedas, registros, documentos, archivos ni recuentos de publicaciones de CDE.",
        "S-05": "Para qué sirve este ejemplo",
        "S-06": "CDE puede facilitar el examen del material registrado y de su contexto. No decide qué es verdadero, no resuelve una disputa ni establece responsabilidad jurídica. El ejemplo siguiente muestra cómo un lector puede mantener diferenciados la fuente, la afirmación, la respuesta, la secuencia de acontecimientos y las cuestiones restantes.",
        "S-07": "La situación ficticia",
        "S-08": "Un participante de ejemplo pide a un equipo de servicio ficticio la fecha de una sesión ficticia de información pública. El material siguiente se ha inventado únicamente con fines explicativos. No es correspondencia, prueba ni un registro sobre ninguna persona o institución real.",
        "S-09": "Un resumen ilustrativo del registro",
        "S-10": "Un Canonical Record es una forma estructurada de reunir material registrado y contexto. Puede ayudar a ver qué se dijo, qué material de origen está disponible, qué ocurrió después y qué sigue siendo incierto. No es un veredicto.",
        "S-11": "Pregunta ilustrativa: / ¿Se proporcionó una fecha para la sesión ficticia de información?",
        "S-12": "Estado ilustrativo: / El ejemplo contiene una solicitud y una respuesta. No contiene material que confirme si posteriormente se proporcionó una fecha.",
        "S-13": "Material y relaciones ilustrativos",
        "S-14": "Declaración ilustrativa del participante / El participante ficticio dice que pidió una fecha para la sesión. / Es una afirmación atribuida: registra lo que dice el participante. No es, por sí sola, una conclusión establecida.",
        "S-15": "Nota de fuente ilustrativa / Una nota ficticia registra que se hizo una solicitud. / Una fuente puede ayudar a comprender de dónde procede la información registrada. Su presencia no prueba que cada afirmación asociada sea verdadera, y su ausencia no probaría que no se hizo ninguna solicitud.",
        "S-16": "Respuesta institucional ilustrativa / El equipo de servicio ficticio dice que comprobará si hay una fecha. / Es una respuesta institucional registrada. No supone necesariamente acuerdo con el relato del participante, admisión, conclusión ni prueba de que se produjera una acción posterior.",
        "S-17": "Cronología y procedencia ilustrativas",
        "S-18": "Antes — solicitud registrada / la declaración del participante y la nota de fuente se incluyen en este ejemplo ficticio.",
        "S-19": "Después — respuesta registrada / la respuesta del equipo de servicio ficticio se incluye en este ejemplo ficticio.",
        "S-20": "Información posterior — no incluida / el ejemplo no contiene material posterior sobre si se proporcionó una fecha.",
        "S-21": "La cronología ayuda a ver la secuencia y la procedencia ayuda a preguntar de dónde procede una afirmación. Ninguna prueba que un hecho causó otro. Un acontecimiento posterior tampoco prueba automáticamente lo que ocurrió antes.",
        "S-22": "Decisiones, acción e implementación / Este ejemplo no contiene ninguna decisión. Si un registro contiene una decisión, el lector debe considerar quién la tomó, la autoridad con la que actuó, qué decidió, los motivos indicados y qué no decidió. / Una decisión, recomendación, promesa o informe de acción no prueba la implementación. La implementación necesita su propio material de apoyo. Cuando ese material falta o está incompleto, el registro debe indicarlo.",
        "S-23": "Qué permanece pendiente o desconocido / Este ejemplo ficticio no incluye una respuesta posterior, una decisión, pruebas de implementación ni pruebas de que ocurriera la sesión ficticia. Esos aspectos son desconocidos o permanecen pendientes dentro de este ejemplo.",
        "S-24": "La ausencia de información en este ejemplo no establece por sí sola que un hecho no ocurriera. Solo significa que el material no se incluye aquí. El lector no debe llenar esa laguna con una suposición.",
        "S-25": "Qué significa la publicación / La publicación pone material a disposición pública conforme a las disposiciones aplicables. Por sí sola no valida una afirmación, no establece que una alegación sea verdadera, no respalda una posición institucional, no establece autoría, no prueba estatus jurídico ni muestra que un asunto esté resuelto. / La disponibilidad pública tampoco permite automáticamente el uso o tratamiento sin restricciones de cada parte del material.",
        "S-26": "Recordatorio final / Este fue un ejemplo didáctico ficticio. No es un registro, documento, institución, persona ni publicación reales de CDE. No puede establecer hechos sobre nadie. Vuelva a Comprender el registro para leer la orientación general.",
        "S-27": "Volver a Comprender el registro",
    },
    "pl": {
        "S-01": "Wróć do Zrozumieć zapis",
        "S-02": "Fikcyjny opracowany przykład — nie jest to rzeczywisty zapis, dokument, sprawa, osoba, instytucja ani publikacja CDE",
        "S-03": "Fikcyjny przykład: jak czytać zapisany materiał",
        "S-04": "Ta strona wykorzystuje wymyślony, niewrażliwy materiał, aby pokazać, jak można czytać razem różne części zapisu. Nie opisuje rzeczywistego zdarzenia ani organizacji. Nie pojawia się w wyszukiwaniu, zapisach, dokumentach, archiwach ani licznikach publikacji CDE.",
        "S-05": "Do czego służy ten przykład",
        "S-06": "CDE może ułatwiać analizę zapisanego materiału i jego kontekstu. Nie rozstrzyga, co jest prawdą, nie rozwiązuje sporu ani nie ustala odpowiedzialności prawnej. Poniższy przykład pokazuje, jak czytelnik może rozróżniać źródło, twierdzenie, odpowiedź, sekwencję zdarzeń i pozostałe pytania.",
        "S-07": "Fikcyjna sytuacja",
        "S-08": "Przykładowy uczestnik prosi fikcyjny zespół usługowy o datę fikcyjnej publicznej sesji informacyjnej. Poniższy materiał został wymyślony wyłącznie dla wyjaśnienia. Nie jest korespondencją, dowodem ani zapisem dotyczącym jakiejkolwiek rzeczywistej osoby lub instytucji.",
        "S-09": "Ilustracyjne podsumowanie zapisu",
        "S-10": "Canonical Record to uporządkowany sposób łączenia zapisanego materiału i kontekstu. Może pomóc zobaczyć, co zostało powiedziane, jaki materiał źródłowy jest dostępny, co wydarzyło się później i co pozostaje niepewne. Nie jest werdyktem.",
        "S-11": "Pytanie ilustracyjne: / Czy podano datę fikcyjnej sesji informacyjnej?",
        "S-12": "Status ilustracyjny: / Przykład zawiera prośbę i odpowiedź. Nie zawiera materiału potwierdzającego, czy data została później podana.",
        "S-13": "Ilustracyjny materiał i relacje",
        "S-14": "Ilustracyjne oświadczenie uczestnika / Fikcyjny uczestnik mówi, że poprosił o datę sesji. / Jest to przypisane twierdzenie: zapisuje to, co mówi uczestnik. Samo w sobie nie jest ustalonym wnioskiem.",
        "S-15": "Ilustracyjna notatka źródłowa / Fikcyjna notatka zapisuje, że złożono prośbę. / Źródło może pomóc zrozumieć, skąd pochodzi zapisana informacja. Jego obecność nie dowodzi prawdziwości każdego powiązanego oświadczenia, a jego brak nie dowodzi, że nie złożono prośby.",
        "S-16": "Ilustracyjna odpowiedź instytucjonalna / Fikcyjny zespół usługowy mówi, że sprawdzi datę. / Jest to zapisana odpowiedź instytucjonalna. Nie oznacza ona koniecznie zgody z relacją uczestnika, przyznania, ustalenia ani dowodu późniejszego działania.",
        "S-17": "Ilustracyjna chronologia i pochodzenie",
        "S-18": "Wcześniej — prośba zapisana / oświadczenie uczestnika i notatka źródłowa są zawarte w tym fikcyjnym przykładzie.",
        "S-19": "Później — odpowiedź zapisana / odpowiedź fikcyjnego zespołu usługowego jest zawarta w tym fikcyjnym przykładzie.",
        "S-20": "Informacje późniejsze — nie uwzględniono / przykład nie zawiera późniejszego materiału o tym, czy podano datę.",
        "S-21": "Chronologia pomaga dostrzec kolejność, a pochodzenie pomaga zapytać, skąd pochodzi oświadczenie. Żadne z nich nie dowodzi, że jedno zdarzenie spowodowało drugie. Późniejsze zdarzenie nie dowodzi automatycznie, co wydarzyło się wcześniej.",
        "S-22": "Decyzje, działanie i wdrożenie / Ten przykład nie zawiera decyzji. Jeżeli zapis zawiera decyzję, czytelnik powinien rozważyć, kto ją podjął, na jakiej podstawie działał, co zdecydował, jakie podano powody i czego nie zdecydował. / Decyzja, zalecenie, obietnica lub informacja o działaniu nie jest dowodem wdrożenia. Wdrożenie wymaga własnego materiału wspierającego. Gdy go brakuje lub jest niepełny, zapis powinien to wskazać.",
        "S-23": "Co pozostaje nierozstrzygnięte lub nieznane / Ten fikcyjny przykład nie zawiera późniejszej odpowiedzi, decyzji, dowodów wdrożenia ani dowodów, że fikcyjna sesja się odbyła. Są one nieznane lub pozostają nierozstrzygnięte.",
        "S-24": "Brak informacji w tym przykładzie sam w sobie nie ustala, że zdarzenie nie nastąpiło. Oznacza jedynie, że materiał nie jest tu zawarty. Czytelnik nie powinien wypełniać tej luki założeniem.",
        "S-25": "Co oznacza publikacja / Publikacja udostępnia materiał publicznie zgodnie z właściwymi ustaleniami publikacyjnymi. Sama w sobie nie waliduje oświadczenia, nie ustala prawdziwości twierdzenia, nie popiera stanowiska instytucjonalnego, nie ustanawia autorstwa, nie dowodzi statusu prawnego ani nie pokazuje, że sprawa została rozwiązana. / Publiczna dostępność nie zezwala również automatycznie na nieograniczone używanie lub przetwarzanie każdej części materiału.",
        "S-26": "Przypomnienie końcowe / Był to fikcyjny przykład dydaktyczny. Nie jest to rzeczywisty zapis, dokument, instytucja, osoba ani publikacja CDE. Nie może ustalać faktów o nikim. Wróć do Zrozumieć zapis, aby przeczytać ogólne wskazówki.",
        "S-27": "Wróć do Zrozumieć zapis",
    },
    "ro": {
        "S-01": "Înapoi la Înțelegerea înregistrării",
        "S-02": "Exemplu fictiv elaborat — nu este o înregistrare, un document, un caz, o persoană, o instituție sau o publicație CDE reală",
        "S-03": "Un exemplu fictiv: citirea materialului înregistrat",
        "S-04": "Această pagină folosește material inventat, nesensibil, pentru a arăta cum pot fi citite împreună diferite părți ale unei înregistrări. Nu descrie un eveniment sau o organizație reală. Nu apare în căutarea, înregistrările, documentele, arhivele sau numărătorile de publicații CDE.",
        "S-05": "Pentru ce este acest exemplu",
        "S-06": "CDE poate face mai ușoară examinarea materialului consemnat și a contextului său. Nu decide ce este adevărat, nu soluționează o dispută și nu stabilește răspunderea juridică. Exemplul de mai jos arată cum un cititor poate păstra distincte sursa, afirmația, răspunsul, succesiunea evenimentelor și întrebările rămase.",
        "S-07": "Situația fictivă",
        "S-08": "Un participant de exemplu solicită unei echipe de servicii fictive data unei sesiuni fictive de informare publică. Materialul de mai jos este inventat numai pentru explicație. Nu este corespondență, probă sau o înregistrare despre vreo persoană ori instituție reală.",
        "S-09": "Un rezumat ilustrativ al înregistrării",
        "S-10": "Un Canonical Record este o modalitate structurată de a reuni materialul înregistrat și contextul. Poate ajuta cititorul să vadă ce s-a spus, ce material sursă este disponibil, ce s-a întâmplat mai târziu și ce rămâne incert. Nu este un verdict.",
        "S-11": "Întrebare ilustrativă: / A fost furnizată o dată pentru sesiunea fictivă de informare?",
        "S-12": "Stare ilustrativă: / Exemplul conține o solicitare și un răspuns. Nu conține material care să confirme dacă a fost furnizată ulterior o dată.",
        "S-13": "Material și relații ilustrative",
        "S-14": "Declarația ilustrativă a participantului / Participantul fictiv spune că a cerut o dată pentru sesiune. / Aceasta este o afirmație atribuită: consemnează ceea ce spune participantul. Nu este, prin ea însăși, o constatare stabilită.",
        "S-15": "Notă sursă ilustrativă / O notă fictivă consemnează că s-a făcut o solicitare. / O sursă poate ajuta cititorul să înțeleagă de unde provine informația consemnată. Prezența ei nu dovedește că fiecare afirmație asociată este adevărată, iar absența ei nu ar dovedi că nu s-a făcut nicio solicitare.",
        "S-16": "Răspuns instituțional ilustrativ / Echipa de servicii fictivă spune că va verifica o dată. / Acesta este un răspuns instituțional consemnat. Nu înseamnă neapărat acord cu relatarea participantului, admitere, constatare sau dovadă că a avut loc o acțiune ulterioară.",
        "S-17": "Cronologie și proveniență ilustrative",
        "S-18": "Mai devreme — solicitare consemnată / declarația participantului și nota sursă sunt incluse în acest exemplu fictiv.",
        "S-19": "Mai târziu — răspuns consemnat / răspunsul echipei de servicii fictive este inclus în acest exemplu fictiv.",
        "S-20": "Informații ulterioare — neincluse / exemplul nu conține material ulterior despre dacă a fost furnizată o dată.",
        "S-21": "Cronologia ajută cititorul să vadă succesiunea, iar proveniența ajută la întrebarea de unde provine o afirmație. Niciuna nu dovedește că un eveniment a cauzat altul. Un eveniment ulterior nu dovedește automat ce s-a întâmplat mai devreme.",
        "S-22": "Decizii, acțiune și implementare / Acest exemplu nu conține nicio decizie. Dacă o înregistrare conține o decizie, cititorul ar trebui să ia în considerare cine a luat-o, autoritatea în baza căreia a acționat, ce a decis, motivele oferite și ce nu a decis. / O decizie, recomandare, promisiune sau raport de acțiune nu este dovada implementării. Implementarea are nevoie de propriul material de sprijin. Când acel material lipsește sau este incomplet, înregistrarea ar trebui să indice acest lucru.",
        "S-23": "Ce rămâne nerezolvat sau necunoscut / Acest exemplu fictiv nu include un răspuns ulterior, o decizie, dovezi ale implementării sau dovezi că sesiunea fictivă a avut loc. Acestea sunt necunoscute sau rămân nerezolvate în acest exemplu.",
        "S-24": "Absența informației din acest exemplu nu stabilește, prin ea însăși, că un eveniment nu a avut loc. Înseamnă doar că materialul nu este inclus aici. Cititorul nu ar trebui să umple această lacună cu o presupunere.",
        "S-25": "Ce înseamnă publicarea / Publicarea pune materialul la dispoziția publicului în cadrul aranjamentelor aplicabile. Nu validează prin ea însăși o afirmație, nu stabilește că o susținere este adevărată, nu sprijină o poziție instituțională, nu stabilește autoratul, nu dovedește statut juridic și nu arată că o chestiune este rezolvată. / Disponibilitatea publică nu permite automat utilizarea sau prelucrarea nerestricționată a fiecărei părți a materialului.",
        "S-26": "Reamintire finală / Acesta a fost un exemplu didactic fictiv. Nu este o înregistrare, un document, o instituție, o persoană sau o publicație CDE reală. Nu poate stabili fapte despre nimeni. Întoarceți-vă la Înțelegerea înregistrării pentru a citi îndrumările generale.",
        "S-27": "Înapoi la Înțelegerea înregistrării",
    },
    "uk": {
        "S-01": "Повернутися до Розуміння запису",
        "S-02": "Вигаданий опрацьований приклад — це не фактичний запис, документ, справа, особа, установа чи публікація CDE",
        "S-03": "Вигаданий приклад: як читати зафіксований матеріал",
        "S-04": "Ця сторінка використовує вигаданий, нечутливий матеріал, щоб показати, як різні частини запису можна читати разом. Вона не описує реальну подію чи організацію. Вона не з’являється в пошуку, записах, документах, архівах чи підрахунках публікацій CDE.",
        "S-05": "Для чого цей приклад",
        "S-06": "CDE може полегшити розгляд зафіксованого матеріалу та його контексту. Він не вирішує, що є правдою, не розв’язує спір і не встановлює юридичну відповідальність. Наведений нижче приклад показує, як читач може розрізняти джерело, твердження, відповідь, послідовність подій і питання, що залишаються.",
        "S-07": "Вигадана ситуація",
        "S-08": "Прикладний учасник просить вигадану сервісну команду надати дату вигаданої публічної інформаційної сесії. Матеріал нижче вигадано лише для пояснення. Це не листування, доказ чи запис про будь-яку реальну особу або установу.",
        "S-09": "Ілюстративний підсумок запису",
        "S-10": "Canonical Record — це структурований спосіб об’єднати зафіксований матеріал і контекст. Він може допомогти читачеві побачити, що було сказано, який вихідний матеріал доступний, що сталося пізніше та що залишається невизначеним. Це не вердикт.",
        "S-11": "Ілюстративне запитання: / Чи було надано дату вигаданої інформаційної сесії?",
        "S-12": "Ілюстративний стан: / Приклад містить запит і відповідь. Він не містить матеріалу, що підтверджує, чи було дату надано пізніше.",
        "S-13": "Ілюстративний матеріал і зв’язки",
        "S-14": "Ілюстративна заява учасника / Вигаданий учасник каже, що попросив дату сесії. / Це приписане твердження: воно фіксує те, що каже учасник. Саме по собі воно не є встановленим висновком.",
        "S-15": "Ілюстративна примітка джерела / Вигадана примітка фіксує, що було зроблено запит. / Джерело може допомогти зрозуміти, звідки походить зафіксована інформація. Його наявність не доводить, що кожне пов’язане твердження є правдивим, а його відсутність не доводить, що запиту не було.",
        "S-16": "Ілюстративна інституційна відповідь / Вигадана сервісна команда каже, що перевірить дату. / Це зафіксована інституційна відповідь. Вона не обов’язково означає згоду з викладом учасника, визнання, висновок чи доказ того, що пізніше відбулася дія.",
        "S-17": "Ілюстративна хронологія та походження",
        "S-18": "Раніше — запит зафіксовано / заяву учасника та примітку джерела включено до цього вигаданого прикладу.",
        "S-19": "Пізніше — відповідь зафіксовано / відповідь вигаданої сервісної команди включено до цього вигаданого прикладу.",
        "S-20": "Подальша інформація — не включена / приклад не містить пізнішого матеріалу про те, чи було надано дату.",
        "S-21": "Хронологія допомагає побачити послідовність, а походження допомагає запитати, звідки походить твердження. Жодне з них не доводить, що одна подія спричинила іншу. Пізніша подія також не доводить автоматично, що сталося раніше.",
        "S-22": "Рішення, дія та виконання / Цей приклад не містить рішення. Якщо запис містить рішення, читачеві слід розглянути, хто його ухвалив, на підставі яких повноважень діяв, що вирішив, які наведено підстави і чого не вирішив. / Рішення, рекомендація, обіцянка чи повідомлення про дію не є доказом виконання. Виконання потребує власного підтвердного матеріалу. Якщо такого матеріалу бракує або він неповний, запис має це зазначити.",
        "S-23": "Що залишається невирішеним або невідомим / Цей вигаданий приклад не містить пізнішої відповіді, рішення, доказів виконання чи доказів того, що вигадана сесія відбулася. Це невідоме або невирішене в межах цього прикладу.",
        "S-24": "Відсутність інформації в цьому прикладі сама по собі не встановлює, що подія не відбулася. Це означає лише, що матеріал тут не включено. Читач не повинен заповнювати цю прогалину припущенням.",
        "S-25": "Що означає публікація / Публікація робить матеріал загальнодоступним відповідно до застосовних умов. Вона сама по собі не підтверджує твердження, не встановлює правдивість заяви, не підтримує інституційну позицію, не встановлює авторство, не доводить юридичний статус і не показує, що питання вирішено. / Загальнодоступність також не дозволяє автоматично необмежено використовувати чи обробляти кожну частину матеріалу.",
        "S-26": "Підсумкове нагадування / Це був вигаданий навчальний приклад. Це не фактичний запис, документ, установа, особа чи публікація CDE. Він не може встановити факти ні про кого. Поверніться до Розуміння запису, щоб прочитати загальні настанови.",
        "S-27": "Повернутися до Розуміння запису",
    },
}

# Fragment counts are derived from the unchanged English explainer's semantic
# structure.  A slash is a catalogue delimiter only where this map requires
# one; translated punctuation is otherwise never split by the renderer.
SYNTHETIC_FRAGMENT_ARITY = {
    "S-01": 1, "S-02": 1, "S-03": 1, "S-04": 1, "S-05": 1,
    "S-06": 1, "S-07": 1, "S-08": 1, "S-09": 1, "S-10": 1,
    "S-11": 2, "S-12": 2, "S-13": 1, "S-14": 3, "S-15": 3,
    "S-16": 3, "S-17": 1, "S-18": 2, "S-19": 2, "S-20": 2,
    "S-21": 1, "S-22": 3, "S-23": 2, "S-24": 1, "S-25": 3,
    "S-26": 2, "S-27": 1,
}


def structural_fragments(language: str, source_id: str) -> tuple[str, ...]:
    """Return reviewed prose in the English template's required fragments."""
    text = SYNTHETIC_EVIDENCE_CATALOGUE[language][source_id]
    expected = SYNTHETIC_FRAGMENT_ARITY[source_id]
    fragments = tuple(part.strip() for part in text.split(" / "))
    if len(fragments) != expected or not all(fragments):
        raise ValueError(f"synthetic_fragment_mismatch:{language}:{source_id}")
    return fragments


def render_synthetic_example(language: str) -> str:
    """Render a script-free, non-operational static translated explainer."""
    if language not in SYNTHETIC_EVIDENCE_CATALOGUE:
        raise ValueError("synthetic_language_unsupported")
    f = lambda source_id: tuple(escape(part) for part in structural_fragments(language, source_id))
    h1, = f("S-03")
    closing_heading, closing_notice = f("S-26")
    notices = f("S-02")[0], closing_notice
    body = [
        f'<article lang="{language}"><p class="fictional-notice">{notices[0]}</p>',
        f'<h1 id="synthetic-example-heading">{h1}</h1><p>{f("S-04")[0]}</p>',
    ]
    h5, = f("S-05")
    body.append(f'<section aria-labelledby="example-purpose-heading"><h2 id="example-purpose-heading">{h5}</h2><p>{f("S-06")[0]}</p></section>')
    h7, = f("S-07")
    body.append(f'<section aria-labelledby="fictional-situation-heading"><h2 id="fictional-situation-heading">{h7}</h2><p>{f("S-08")[0]}</p></section>')
    h9, = f("S-09"); q = f("S-11"); status = f("S-12")
    body.append(f'<section aria-labelledby="record-summary-heading"><h2 id="record-summary-heading">{h9}</h2><p>{f("S-10")[0]}</p><div class="example-panel" aria-label="Illustrative record summary"><p><strong>{q[0]}</strong> {q[1]}</p><p><strong>{status[0]}</strong> {status[1]}</p></div></section>')
    h13, = f("S-13")
    material = [f'<section aria-labelledby="materials-heading"><h2 id="materials-heading">{h13}</h2>']
    for source_id in ("S-14", "S-15", "S-16"):
        title, first, second = f(source_id)
        material.append(f'<div class="example-panel"><h3>{title}</h3><p>{first}</p><p>{second}</p></div>')
    material.append("</section>")
    body.append("".join(material))
    h17, = f("S-17")
    chronology = [f'<section aria-labelledby="chronology-heading"><h2 id="chronology-heading">{h17}</h2>']
    for source_id in ("S-18", "S-19", "S-20"):
        title, text = f(source_id)
        chronology.append(f'<div class="chronology-entry"><h3>{title}</h3><p>{text}</p></div>')
    chronology.append(f'<p>{f("S-21")[0]}</p></section>')
    body.append("".join(chronology))
    h22, p22a, p22b = f("S-22")
    body.append(f'<section aria-labelledby="implementation-heading"><h2 id="implementation-heading">{h22}</h2><p>{p22a}</p><p>{p22b}</p></section>')
    h23, p23 = f("S-23")
    body.append(f'<section aria-labelledby="outstanding-heading"><h2 id="outstanding-heading">{h23}</h2><p>{p23}</p><p>{f("S-24")[0]}</p></section>')
    h25, p25a, p25b = f("S-25")
    body.append(f'<section aria-labelledby="publication-heading"><h2 id="publication-heading">{h25}</h2><p>{p25a}</p><p>{p25b}</p></section>')
    body.append(f'<section aria-labelledby="closing-heading"><h2 id="closing-heading">{closing_heading}</h2><p class="fictional-notice">{notices[1]}</p></section></article>')
    link = f("S-01")[0]
    styles = '*{box-sizing:border-box}body{margin:0;background:#07111f;color:#f4f8ff;font:1rem/1.6 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}main{width:min(900px,calc(100% - 32px));margin:48px auto;padding:32px;background:#0d1c2d;border:1px solid #254260;border-radius:14px}nav{display:flex;flex-wrap:wrap;gap:12px 20px;margin-bottom:24px}a{color:#b9e4ff;text-decoration-thickness:2px;text-underline-offset:.16em;overflow-wrap:anywhere}a:focus-visible{outline:3px solid #fff;outline-offset:3px}h1,h2,h3{line-height:1.25;overflow-wrap:anywhere}h2{margin-top:2rem}h3{margin-bottom:.25rem}.fictional-notice{border:2px solid #8fdbdf;padding:16px;color:#f4f8ff;font-weight:700}.example-panel{margin-top:1rem;padding:18px;border:1px solid #254260;border-radius:8px;background:#10243a}.chronology-entry{margin-top:1rem;padding-left:16px;border-left:4px solid #8fdbdf}p{overflow-wrap:anywhere}.return-nav{margin-top:2rem;padding-top:1rem;border-top:1px solid #254260}@media(max-width:600px){main{width:calc(100% - 24px);margin:24px auto;padding:20px}.example-panel{padding:14px}}'
    return (f'<!doctype html><html lang="{language}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{h1} — Civic Decision Engine</title><style>{styles}</style></head><body><main aria-labelledby="synthetic-example-heading"><nav aria-label="Example navigation"><a href="/understanding-the-record">{link}</a></nav>'
            + "".join(body)
            + f'<nav class="return-nav" aria-label="Return navigation"><a href="/understanding-the-record">{f("S-27")[0]}</a></nav></main></body></html>')
