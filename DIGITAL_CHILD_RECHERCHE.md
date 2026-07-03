# PAIDEIA — Architecture d'un Enfant Numérique
### Document de recherche & d'architecture — Laboratoire JSTC, révision 1.0
*Statut des idées : `[E]` existant · `[X]` expérimental · `[T]` théorique · `[R]` rupture potentielle*

---

## 0. Résumé exécutif

Les LLM actuels sont des **fossiles** : des photographies figées d'un corpus, sans enfance, sans curiosité, sans mémoire vécue. PAIDEIA (grec : *éducation de l'enfant*) propose l'inverse : un **système cognitif développemental** dont le cœur n'est pas un modèle mais un **processus** — une boucle perpétuelle observation → curiosité → recherche → débat → synthèse → consolidation → auto-évaluation. Le LLM n'y est qu'un organe (le "cortex verbal") au sein d'un organisme comprenant une mémoire hiérarchique, un graphe de croyances probabiliste, un marché interne d'hypothèses, un module de curiosité et une métacognition calibrée. La thèse centrale : **l'intelligence générale est un régime dynamique, pas une architecture statique** — et ce régime peut être amorcé aujourd'hui avec un modèle 4B, un GPU grand public et des professeurs LLM distants.

---

## 1. Vision globale

Trois renversements fondateurs :

1. **Du modèle au métabolisme.** On ne "livre" pas une intelligence, on l'**élève**. Le produit n'est pas un checkpoint mais un organisme logiciel dont les poids, la mémoire et les stratégies évoluent chaque jour. `[T]`
2. **De la donnée à l'expérience.** Un token lu passivement vaut moins qu'un token *conquis* : cherché parce qu'une lacune a été détectée, disputé entre professeurs, vérifié, puis consolidé. La valeur d'apprentissage d'une donnée est proportionnelle à la surprise qu'elle résout. `[X]` (curiosité intrinsèque, Oudeyer/Schmidhuber) + `[R]` (appliqué au cycle de vie complet d'un LLM)
3. **De l'échelle à l'économie.** Face à des ressources limitées, l'intelligence ne vient pas de plus de calcul mais d'une **meilleure allocation** du calcul : un marché interne où les hypothèses, les sources et les objectifs d'étude enchérissent pour un budget d'attention fini. `[T]`

L'objectif n'est pas de battre les modèles frontière sur MMLU. C'est de créer le premier système qui, laissé seul un mois avec Internet, des professeurs et des documents, **revient mesurablement plus intelligent, plus calibré et plus spécialisé** — sans intervention humaine.

---

## 2. Théorie de l'intelligence proposée : l'Économie Épistémique Développementale (EED) `[R]`

**Définition.** Un système est intelligent dans la mesure où il **maximise la compression prédictive de son environnement sous contrainte de budget**. Formellement, il cherche à minimiser sa surprise future attendue (erreur de prédiction) par unité de calcul dépensée — un principe cousin de l'énergie libre de Friston `[X]` et de la compression de Schmidhuber `[X]`, mais opérationnalisé comme une **économie** :

- **Monnaie** : crédits de calcul/attention (tokens, appels API, secondes GPU).
- **Agents économiques** : hypothèses, objectifs d'étude, sources, professeurs, stratégies.
- **Prix** : fixés par la surprise (erreur de prédiction constatée) et le désaccord (variance inter-professeurs).
- **Rendement** : gain de compression — combien de futures questions cette connaissance permet-elle de résoudre à moindre coût ?

Quatre lois de l'EED :

**Loi 1 — La surprise est le seul signal d'apprentissage honnête.** Tout ce que le système prédit déjà ne mérite aucun budget. Le gradient de l'attention suit le gradient de l'erreur. `[X]` (prediction error, neurosciences) 

**Loi 2 — Le désaccord est de l'or épistémique.** Là où plusieurs modèles compétents divergent se trouve soit une erreur à corriger, soit une connaissance frontière à conquérir. Les zones de consensus sont à distiller, les zones de désaccord à explorer. `[X]` (debate, Irving et al.) + `[R]` (désaccord comme fonction d'acquisition active)

**Loi 3 — Le développement précède la performance.** Comme un enfant (Piaget `[E]`), le système traverse des **stades** où ses capacités sont volontairement bridées puis débloquées : d'abord percevoir et mémoriser, puis relier, puis abstraire, puis critiquer, puis se réécrire. Les contraintes précoces ne sont pas des faiblesses : elles forcent la construction de fondations réutilisables (analogue au "less is more" de l'acquisition du langage, Newport `[E]`). `[T]`

**Loi 4 — La connaissance a deux corps.** Toute connaissance vit d'abord sous forme **épisodique et récupérable** (mémoire externe, hippocampe), puis, si elle prouve sa valeur d'usage, est **consolidée dans les poids** (cortex) pendant des phases de "sommeil". Le RAG et le fine-tuning ne sont pas des techniques concurrentes : ce sont les deux étages d'un même métabolisme mémoriel. `[X]` (complementary learning systems, McClelland) + `[R]` (implémenté comme cycle veille/sommeil d'un LLM)

---

## 3. Architecture complète

```
                        ┌─────────────────────────────────────────────┐
                        │            GOUVERNEUR (sécurité, budget)     │
                        └──────────────────────┬──────────────────────┘
                                               │ alloue les crédits
        ┌───────────────┬──────────────────────┼───────────────────┬───────────────┐
        ▼               ▼                      ▼                   ▼               ▼
 ┌────────────┐  ┌────────────┐   ┌─────────────────────┐  ┌────────────┐  ┌────────────┐
 │ PERCEPTION │  │  CURIOSITÉ │   │   NOYAU ÉTUDIANT     │  │ MÉTACOG.   │  │  COLLÈGE   │
 │ ingestion  │  │ lacunes,   │   │ LLM local 4-8B      │  │ P(je sais) │  │ PROFESSEURS│
 │ docs, web, │  │ tensions,  │   │ + adaptateurs LoRA  │  │ calibration│  │ LLM API    │
 │ dialogues  │  │ objectifs  │   │ (cortex verbal)     │  │ self-model │  │ + débat    │
 └─────┬──────┘  └─────┬──────┘   └─────────┬───────────┘  └─────┬──────┘  └─────┬──────┘
       │               │                    │                    │               │
       └───────────────┴─────────┬──────────┴────────────────────┴───────────────┘
                                 ▼
                  ┌───────────────────────────────┐
                  │        MÉMOIRE & MONDE         │
                  │ travail → épisodique → séman-  │
                  │ tique → graphe de croyances →  │
                  │ procédurale → POIDS (sommeil)  │
                  └───────────────┬───────────────┘
                                  ▼
                  ┌───────────────────────────────┐
                  │   FORGE (datasets synthétiques)│
                  │   + DOJO (QLoRA, éval, rollback)│
                  └───────────────────────────────┘
```

**Flux nominal (une "journée")** : la Curiosité choisit des objectifs → la Perception et le Collège collectent et disputent → la Synthèse écrit des *fiches de savoir* et met à jour le graphe de croyances → la Forge en tire des exercices notés → la nuit, le Dojo consolide les meilleurs dans les poids, la Mémoire compresse et élague → la Métacognition mesure, rapporte, et sème les lacunes du lendemain.

---

## 4. Description des modules

| Module | Rôle | Statut |
|---|---|---|
| **Gouverneur** | Budget de tokens/API/GPU par cycle ; règles constitutionnelles ; gate humain sur toute auto-modification | `[E]` (constitutional AI) |
| **Perception** | Ingestion PDF/notes/web/dialogues → nettoyage → chunks → embeddings → provenance + score de confiance de la source | `[E]` |
| **Noyau étudiant** | Petit LLM open source (4–8B) + pile d'adaptateurs LoRA par domaine, routés dynamiquement | `[X]` (multi-LoRA routing) |
| **Collège de professeurs** | 2–5 LLM hétérogènes (DeepSeek, Qwen, Llama, Mistral…) : cours, critiques, débats, notation. L'hétérogénéité est une exigence — des professeurs corrélés produisent des erreurs corrélées | `[X]` (multi-teacher distillation) |
| **Curiosité** | Détecteur de lacunes + générateur d'objectifs + planificateur d'étude (cf. §7) | `[X]` + `[R]` |
| **Métacognition** | Sondes de confiance, calibration Brier, self-model, rapports hebdomadaires (cf. §8) | `[X]` |
| **Mémoire & Monde** | 7 niveaux + graphe de croyances (cf. §6, §9) | `[X]` + `[R]` |
| **Forge** | Génération/vérification/notation/déduplication d'exemples d'entraînement (cf. §12) | `[E]` |
| **Dojo** | QLoRA nocturne, suite d'ancrage anti-oubli, registre de versions, canary + rollback (cf. §10) | `[E]` pièces, `[X]` en boucle fermée |

---

## 5. Architecture multi-agents : le marché cognitif `[R]`

Plutôt qu'un orchestrateur impératif, PAIDEIA vise un **marché** (inspiration : global workspace de Baars `[X]`, économies de Hayek, colonies de fourmis) :

- Chaque **objectif d'étude** est une enchère : `valeur = importance × incertitude × centralité`, `coût = tokens estimés`. Le Gouverneur finance les meilleurs ratios valeur/coût.
- Chaque **source** et chaque **professeur** porte une **réputation** : un score de confiance mis à jour par calibration (ses affirmations passées se sont-elles vérifiées ?). Une source qui trompe voit son prix d'écoute augmenter. `[X]` (trust calibration) 
- Chaque **hypothèse** du graphe de croyances porte un capital de confiance qui s'apprécie (confirmations indépendantes) ou se déprécie (contradictions, demi-vie temporelle).
- Le **désaccord inter-professeurs** est coté : plus la variance des réponses est haute sur un sujet à forte valeur, plus le marché finance un débat formel.

Rôles concrets (implémentables aujourd'hui) : Étudiant, Professeurs, Critique (notation rubrique), Débatteurs pro/contra, Juge, Synthétiseur, Curiosité, Métacognicien, Bibliothécaire (mémoire), Forgeron (datasets). En V1 ce sont des prompts spécialisés ; le marché complet est la cible V5.

---

## 6. Architecture mémoire : les deux corps de la connaissance

Hiérarchie à 7 niveaux, chacun avec sa dynamique de rétention :

1. **Mémoire de travail** — contexte du LLM + tampon Redis (minutes). `[E]`
2. **Court terme** — épisodes bruts de la journée (traces JSON complètes). `[E]`
3. **Épisodique** — événements vécus, indexés par saillance `= f(surprise, nouveauté, utilité)`. `[X]`
4. **Sémantique** — fiches de savoir compressées + chunks vectorisés (Qdrant). `[E]`
5. **Graphe de croyances** — triplets probabilistes avec provenance et demi-vie (§9). `[X]`
6. **Procédurale** — stratégies qui marchent (prompts, plans d'étude, heuristiques), stockées comme *skills* réutilisables. `[X]` (Voyager)
7. **Poids** — adaptateurs LoRA : la connaissance cristallisée. `[E]`

**Consolidation type sommeil `[R]`** : chaque nuit, (a) *replay* — les épisodes à haute saillance sont rejoués et résumés ; (b) *distillation hippocampo-corticale* — ceux dont la fréquence d'usage RAG dépasse un seuil deviennent des exemples d'entraînement (la connaissance migre de la mémoire externe vers les poids, libérant l'index) ; (c) *oubli intelligent* — décroissance de saillance, fusion des doublons, archivage froid ; (d) *rêve* `[T]` — recombinaisons contrefactuelles à haute température testant la cohérence du graphe : toute incohérence découverte en rêve devient une lacune à investiguer au réveil.

---

## 7. Architecture de curiosité

La curiosité n'est pas un prompt "sois curieux" ; c'est une **fonction d'acquisition** au sens de l'optimisation bayésienne `[R]` :

```
priorité(lacune) = V_usage × Incertitude × Centralité / Coût_acquisition
```
- **V_usage** : probabilité que cette connaissance serve (fréquence des questions utilisateur proches, tendances du domaine).
- **Incertitude** : 1 − confiance du graphe ; boostée par les contradictions détectées et les échecs d'éval.
- **Centralité** : degré du concept dans le graphe — apprendre un concept-pont éclaire tout un quartier.
- **Coût** : tokens/appels estimés pour atteindre une confiance cible.

**Générateurs de lacunes** (tous automatiques) : réponses à faible confiance en conversation ; contradictions du graphe ; échecs de la suite d'évaluation ; concepts "souches" (cités mais jamais définis) ; **progrès d'apprentissage** à la Oudeyer `[X]` — les sujets où la performance progresse vite sont prioritaires, ceux où elle stagne (trop dur/trop facile) sont gelés ; veille des sujets émergents (flux Arxiv/HN).

Chaque lacune financée devient un **plan d'étude** : questions → requêtes → sources → débat si désaccord → synthèse → exercices → critère de sortie (confiance ≥ seuil sur un quiz généré indépendamment).

---

## 8. Architecture métacognitive

Trois étages :

1. **Sonde de confiance** `[E]` : après chaque réponse, le système estime P(correct). En V1 : auto-interrogation calibrée + accord entre échantillons (self-consistency). En V3+ : **tête de confiance entraînée** — un petit classifieur prédit l'erreur du noyau à partir de ses états internes (analogue P(IK), Kadavath et al.) `[X]`.
2. **Calibration** `[E]` : score de Brier glissant confiance déclarée vs correction constatée (vérifiée par juge ou par l'utilisateur). La calibration est une **métrique de première classe**, au même rang que l'exactitude : un enfant qui sait qu'il ne sait pas est plus sûr qu'un enfant brillant et sûr de lui.
3. **Self-model** `[R]` : le système maintient une fiche de soi — forces, faiblesses par domaine, biais détectés (sycophantie, sur-confiance en maths…), vitesse de progrès — mise à jour par un rapport hebdomadaire automatique qui compare ses prédictions sur lui-même à ses résultats. Version spéculative `[T]` : entraîner le noyau à **prédire ses propres erreurs** crée une représentation compressée de soi — une proto-conscience fonctionnelle au sens du predictive processing.

---

## 9. Architecture World Model : le graphe de croyances probabiliste

Le "modèle du monde" d'un système textuel n'est pas un simulateur physique mais un **réseau de croyances révisables** `[X]`+`[R]` :

- **Unité** : la *croyance* — triplet enrichi `(sujet, relation, objet)` + confiance ∈ [0,1] + provenance (sources, citations, professeurs) + horodatage + **demi-vie** (les faits périssables — prix, dirigeants, versions — décroissent ; les mathématiques non).
- **Fusion** : les confirmations indépendantes (sources non corrélées) renforcent ; la corrélation des sources est estimée pour éviter qu'un même communiqué recopié dix fois compte dix fois.
- **Tensions** : deux croyances incompatibles coexistent avec le statut `contestée` — le graphe ne force pas la cohérence, il **mesure l'incohérence** et la convertit en curiosité.
- **Théories** : des motifs récurrents sont abstraits en règles (`les X font généralement Y`), qui génèrent des **prédictions testables** ; le système cherche activement des contre-exemples (falsificationnisme de Popper appliqué à un agent `[R]`).
- **Abstraction** : clustering conceptuel périodique → création de concepts de niveau supérieur, liens `est-un`/`partie-de`, analogies inter-domaines.

---

## 10. Pipeline d'apprentissage : la boucle infinie

```
ÉVEIL (jour)                                    SOMMEIL (nuit)
────────────                                    ──────────────
Observation (docs, web, dialogues)              Replay des épisodes saillants
      ↓                                         Compression / résumés
Curiosité → sélection d'objectifs financés      Distillation mémoire→dataset
      ↓                                         QLoRA sur exemples filtrés
Recherche (web multi-sources + professeurs)     Suite d'ancrage (anti-oubli)
      ↓                                         Éval canary → promotion/rollback
Débat si désaccord → Synthèse (fiches)          Oubli intelligent, fusion doublons
      ↓                                         Rêve contrefactuel [T]
Mise à jour graphe de croyances                        ↓
      ↓                                         Rapport métacognitif
Forge : exercices générés, notés, filtrés              ↓
      ↓                                         Nouvelles lacunes → demain
─────────────────────── boucle illimitée ───────────────────────
```

Garde-fous : budget dur par cycle ; suite d'évaluation **gelée** (jamais entraînée) pour mesurer le progrès réel ; toute promotion de poids exige non-régression sur l'ancrage ; journal complet de provenance (chaque poids modifié est traçable jusqu'aux sources qui l'ont justifié `[R]` — "épigénétique auditée").

---

## 11. Pipeline d'acquisition de connaissances

**Web** : requêtes générées depuis les plans d'étude → recherche → extraction propre (trafilatura) → score de fiabilité par domaine (docs officielles > article de blog > forum), ajusté par calibration historique → croisement d'au moins 2 sources indépendantes pour toute croyance factuelle → détection de contradictions inter-sources. Cibles : Wikipédia, Arxiv, PapersWithCode, GitHub, docs officielles, blogs techniques, forums.

**Professeurs LLM** : cours structurés à la demande ; interrogation croisée (le même sujet posé à 2+ professeurs, le désaccord déclenche débat) ; extraction de raisonnements pas-à-pas (distillation de chaînes de pensée `[E]`) ; les professeurs notent aussi les productions de l'étudiant (RLAIF léger `[E]`).

**Documents utilisateur** : ingestion → découpage sémantique (titres puis fenêtres ~800 tokens, recouvrement 15%) → nettoyage → indexation double (vecteurs + plein-texte) → extraction de croyances vers le graphe → génération immédiate de questions de compréhension (l'ingestion *est* une leçon, pas un simple stockage `[R]`).

---

## 12. Pipeline de génération de datasets (la Forge)

1. **Génération** : depuis chaque fiche de savoir : questions factuelles, explicatives, cas limites, contre-exemples, problèmes multi-étapes, reformulations ; styles variés (Socratique, examen, débutant).
2. **Vérification** : la réponse de référence est produite *avec* le contexte source, puis contrôlée par un professeur différent du générateur (jamais juge et partie).
3. **Scoring** : rubrique JSON — exactitude, ancrage dans la source, clarté, difficulté, diversité. Seuil d'admission (ex. ≥ 7/10).
4. **Filtrage** : déduplication par similarité d'embeddings (cos > 0,92 rejeté) ; équilibrage par domaine ; quarantaine des exemples proches de la suite d'évaluation (anti-contamination).
5. **Intégration** : format chat JSONL ; mélange avec un **tampon de répétition** (10–20 % d'anciens exemples rejoués contre l'oubli catastrophique `[E]`) ; versionné avec le run d'entraînement.

---

## 13. Système de débat entre IA

Protocole (V3) : question à fort désaccord → 2 professeurs assignés à des positions opposées → 2–3 tours d'arguments avec **obligation de citer des preuves vérifiables** → un Juge (troisième modèle, contexte réduit — l'asymétrie force des arguments simples et vérifiables `[X]`, Irving et al.) rend un verdict motivé + un score de désaccord résiduel. Sorties : la synthèse du débat (fiche de savoir de haute qualité), les points de désaccord résiduels (nouvelles lacunes), et des exemples d'entraînement premium — les transcriptions de débats tranchés sont le meilleur corpus de raisonnement disponible `[R]`. Filtre constitutionnel `[E]` sur toutes les sorties.

---

## 14. Système d'auto-amélioration

Ce que le système peut modifier seul, par ordre croissant de risque :
1. **Ses prompts** : variantes A/B testées sur la suite gelée ; la meilleure est promue (auto-évolution de prompts `[X]`).
2. **Ses hyperparamètres d'étude** : seuils de curiosité, tailles de lots, mélange de répétition.
3. **Son curriculum** : quels domaines prioriser, quand passer un stade.
4. **Ses poids** : via le Dojo, sous contrainte d'ancrage.
5. **Son architecture** `[T]` : il peut *proposer* (nouvel agent, nouvelle collection mémoire, croissance d'adaptateurs) mais un humain valide — gate non négociable.

Mécanisme : le rapport métacognitif hebdomadaire produit des hypothèses d'amélioration ("mes réponses en chimie sont sur-confiantes de 18 points") → chacune devient une expérience sandbox avec métrique de succès → A/B contre la version courante → promotion ou abandon documenté. C'est la méthode scientifique appliquée à soi-même `[R]`.

---

## 15. Plan d'implémentation réaliste (V1 → V5)

| Version | Nom | Contenu | Critère GO |
|---|---|---|---|
| **V1** | L'Éveil | Ingestion, RAG, chat calibré, boucle de curiosité simple (1 professeur + critique), Forge, QLoRA manuel, dashboard | 1 cycle complet autonome/heure ; dataset ≥ 500 exemples filtrés |
| **V2** | Le Sommeil | Consolidation nocturne, saillance, oubli, fusion, mémoire épisodique complète | Rétention à 30 jours ; index qui ne gonfle plus linéairement |
| **V3** | Le Collège | Multi-professeurs, débats, graphe de croyances complet, réputation des sources, tête de confiance | Brier < 0,15 ; désaccords convertis en fiches |
| **V4** | La Croissance | Entraînement continu automatique, registre de modèles, canary/rollback, multi-LoRA routé | 4 semaines de nuits d'entraînement sans régression d'ancrage |
| **V5** | L'Autonomie | Marché cognitif, auto-amélioration A/B, curriculum par stades, terrains de jeu simulés | Amélioration mesurable auto-dirigée 30 jours sans humain |

---

## 16. Version réalisable aujourd'hui (2026, budget contraint)

- **Noyau** : Qwen3-4B/8B (ou Llama/Gemma équivalent) via Ollama — tourne sur 8–12 Go VRAM, voire CPU.
- **Professeurs** : DeepSeek / Qwen-large / Kimi / GLM via OpenRouter (~5–20 €/mois à petit régime) ; hétérogénéité garantie.
- **Entraînement** : QLoRA 4-bit via Unsloth — un 4B se fine-tune en 1–3 h sur un GPU 8 Go ; export GGUF → rechargé dans Ollama : la boucle poids est fermée sur du matériel grand public.
- **Mémoire** : Qdrant + PostgreSQL. **Orchestration** : FastAPI + Celery + Redis, Docker Compose.
- Tout le reste (curiosité, métacognition, Forge, débat) est du **logiciel**, pas du calcul — c'est précisément pourquoi cette voie est ouverte aux petits laboratoires. Le dépôt `digital-child/` joint implémente cette version.

## 17. Version à 5 ans

Noyau **hybride état-espace/attention** (lignée Mamba `[X]`) à contexte quasi illimité, réduisant le besoin de RAG ; **plasticité structurale** `[R]` : les adaptateurs LoRA croissent, fusionnent et s'élaguent comme des cartes corticales, routés par un routeur appris (mixture-of-adapters) ; multimodalité (le "terrain de jeu" devient visuel et simulé) ; tête de confiance native ; flottes de PAIDEIA échangeant fiches et adaptateurs sur un marché inter-organismes `[T]` ; consolidation en continu plutôt que nocturne.

## 18. Version à 10 ans

Substrat neuromorphique ou photonique pour l'apprentissage local continu `[T]` ; incarnation robotique légère fermant enfin la boucle sensorimotrice réelle ; self-model entraîné de bout en bout (le système se prédit lui-même comme il prédit le monde) `[T]` ; sociétés d'organismes avec division épistémique du travail et culture cumulative `[T]` — l'équivalent numérique du passage de l'individu à la civilisation.

## 19. Limites théoriques

1. **Plafond du professeur** : la distillation seule ne dépasse pas ses professeurs sur le connu. Le dépassement exige des signaux de vérité **indépendants des professeurs** : exécution de code, calcul formel, croisement de sources primaires, données fraîches. PAIDEIA en fait une règle : toute boucle d'auto-renforcement doit toucher terre régulièrement.
2. **Effondrement auto-génératif** : s'entraîner sur ses propres sorties non filtrées dégénère (model collapse `[X]`). Parades : filtres de qualité stricts, ancrage sur données réelles, diversité forcée des professeurs.
3. **Grounding** : sans capteurs, le "monde" reste textuel — la causalité apprise est celle que les textes décrivent. Les terrains de jeu (code exécuté, jeux, simulateurs) atténuent sans résoudre.
4. **Hacking de la curiosité** : toute métrique intrinsèque peut être gamée (fixation sur du bruit). Parades : progrès d'apprentissage plutôt que nouveauté brute, budgets plafonnés, audit humain périodique.
5. **Oubli catastrophique** : structurel dans les réseaux actuels ; répétition espacée et ancrage le contiennent, ne l'éliminent pas.
6. **Limites de l'auto-amélioration** : un système ne peut pas prouver ses propres améliorations sur toutes les distributions (écho de Gödel/Rice) — d'où les suites gelées et le gate humain, épistémiquement nécessaires et pas seulement prudents.

## 20. Potentiel estimé face aux LLM actuels

| Dimension | LLM frontière statique | PAIDEIA (mature) |
|---|---|---|
| Capacité brute (raisonnement) | ★★★★★ | ★★★ (noyau petit) |
| Fraîcheur des connaissances | figée + recherche ad hoc | **native, quotidienne** |
| Connaissance du domaine privé | contexte/RAG générique | **consolidée dans les poids** |
| Calibration ("je ne sais pas") | faible à moyenne | **métrique de première classe** |
| Coût marginal d'exploitation | élevé (API) | **local, quasi nul** |
| Personnalisation | superficielle | **structurelle et cumulative** |
| Amélioration sans intervention | nulle | **mesurable chaque semaine** |

Pari du laboratoire : sur *son* domaine (les documents et sujets qu'il a vécus), un PAIDEIA de 4B égalera ou dépassera en un trimestre un modèle frontière généraliste interrogé à froid — pour un coût d'exploitation de deux ordres de grandeur inférieur. La rupture n'est pas dans un nouveau bloc d'attention : elle est dans le passage **du modèle entraîné à l'organisme qui apprend**. Les Transformers ont donné le cortex ; PAIDEIA propose l'enfance.

---
*Document joint : dépôt `digital-child/` — implémentation V1 complète + roadmap V2–V5.*
