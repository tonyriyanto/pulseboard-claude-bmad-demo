# IMPLEM_GITLAB.md — La boucle PulseBoard sur GitLab Ultimate (Self-Managed)

Objectif : reproduire sur une instance GitLab **Self-Managed** avec abonnement **Ultimate** la
boucle décrite pour GitHub dans `CLAUDE_DEPLOY.md` :

```text
Mainteneur demande → agent Claude → story BMAD + code + tests → Merge Request (pipeline)
→ approbation et merge humains → validation du déploiement → GitLab Pages
```

> **Non testé.** Ce document est construit à partir des documentations officielles (liens au §10,
> lues le 20/12/2026). Aucun projet GitLab n'a été créé ni exécuté. Seuls le script de garde et
> les commandes Python des jobs ont été essayés en local. Les points marqués **à vérifier** ne
> sont pas confirmés par la documentation lue.

## Sommaire

1. [Ce qui change par rapport à GitHub](#1-ce-qui-change-par-rapport-à-github)
2. [Choisir le moteur d'agent](#2-choisir-le-moteur-dagent)
3. [Socle commun](#3-socle-commun)
4. [Voie A — Claude Code dans GitLab CI](#4-voie-a--claude-code-dans-gitlab-ci),
   dont [4.7 Entreprise sans Duo](#47-entreprise-sans-duo--vertex-ai-ou-bedrock)
5. [Voie B — Duo Agent Platform, agent externe Claude](#5-voie-b--duo-agent-platform-agent-externe-claude)
6. [Humain dans la boucle](#6-humain-dans-la-boucle)
7. [Points de vigilance](#7-points-de-vigilance)
8. [Recette de validation](#8-recette-de-validation)
9. [À vérifier avant de s'engager](#9-à-vérifier-avant-de-sengager)
10. [Sources](#10-sources)

## 1. Ce qui change par rapport à GitHub

Les routines et les sessions cloud Claude Code **ne gèrent pas GitLab** : le clonage dans
l'environnement Anthropic et la création de PR exigent GitHub. La routine doit être remplacée.

| GitHub (actuel) | GitLab |
| :--- | :--- |
| Pull Request | Merge Request (MR) |
| Routine Claude Code | Job CI (voie A) ou agent externe Duo (voie B) |
| Claude GitHub App | Jeton de projet (A) ou compte de service (B) |
| GitHub Actions `ci.yml` / `pages.yml` | `.gitlab-ci.yml` |
| Ruleset `protect-main` | Branche protégée + réglages de MR |
| Environnement `github-pages` | Environnement protégé + approbation de déploiement |
| `gh api` | API REST GitLab (`curl`) |
| GitHub Pages | GitLab Pages |

## 2. Choisir le moteur d'agent

| Critère | Voie A — Claude Code en CI | Voie B — Agent externe Duo |
| :--- | :--- | :--- |
| Déclencheur | Label `claude-ready` (webhook) | Mention, assignation ou relecteur. **Pas de label** |
| Prompt | Maîtrisé, versionné | Via le commentaire et le dépôt (**à vérifier**) |
| Identifiants modèle | Clé API, Vertex ou Bedrock à fournir | Gérés par GitLab, rien à configurer |
| Coût | Tokens chez le fournisseur + minutes de runner | Facturation GitLab (**à vérifier**) |
| Branches | Libres (`feat/issue-…`) | `duo/(fix\|feature\|refactor\|docs)/…` |
| Statut | Intégration en **bêta**, maintenue par GitLab | Agents gérés en **« Experiment »** sur Self-Managed |
| Effort | Webhook, script de garde, jetons à gérer | Activation dans l'interface |
| Abonnement Claude existant | Non documenté (voir §4.3) | Non utilisé |

- **Voie A** si vous voulez le même comportement que sur GitHub, ou si vos données doivent
  passer par votre propre compte Vertex ou Bedrock.
- **Voie B** si vous ne voulez gérer aucune clé et acceptez une fonction expérimentale.

**Entreprise sans Duo** (cybersécurité, statut en France) : voie A avec Vertex AI ou Bedrock,
voir [§4.7](#47-entreprise-sans-duo--vertex-ai-ou-bedrock).

Ultimate couvre les fonctions Premium utilisées ici (approbations de MR et de déploiement,
Duo Agent Platform).

## 3. Socle commun

### 3.1 Prérequis de l'instance

| Élément | Détail |
| :--- | :--- |
| Version | Récente. Voie B : agents gérés activables à partir de 18.6, en « Experiment ». |
| Runners | Au moins un runner Docker. Voie A : un runner **dédié** à l'agent (tag `claude`). |
| Réseau sortant | Depuis les runners : PyPI (ou miroir) et l'API du modèle. |
| Pages | Un administrateur doit le **configurer** sur Self-Managed. |
| Rôles | Administrateur (réglages d'instance), Maintainer ou Owner (projet). |

### 3.2 Importer le dépôt

**New project → Import project → Repository by URL**, avec
`https://github.com/tonyriyanto/pulseboard-claude-bmad-demo.git`. La source d'import
« Repository by URL » doit être autorisée par l'administrateur. Les Issues et MR ne sont pas
importées par cette méthode.

### 3.3 Labels

```bash
GL=https://gitlab.example.com/api/v4
PROJECT_ID=123
# TOKEN : jeton personnel d'un Maintainer, portée api
for l in "claude-ready|#0E8A16" "claude-in-progress|#FBCA04" "claude-pr-opened|#1D76DB" \
         "claude-blocked|#B60205" "bmad-story|#5319E7" "demo|#C5DEF5"; do
  curl --fail --header "PRIVATE-TOKEN: $TOKEN" --data-urlencode "name=${l%|*}" \
       --data-urlencode "color=${l#*|}" "$GL/projects/$PROJECT_ID/labels"
done
```

Le label `claude-pr-opened` peut être conservé tel quel : « PR » y désigne la MR.

### 3.4 Pipeline : `.gitlab-ci.yml`

Il remplace `.github/workflows/ci.yml` et `pages.yml`. La voie A y ajoute le job du §4.4.

```yaml
stages: [agent, test, deploy]

workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_PIPELINE_SOURCE == "trigger"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

test-and-build:
  stage: test
  image: python:3.11-slim
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_PIPELINE_SOURCE == "push" && $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
  script:
    - pip install -e ".[dev]"
    - ruff check .
    - pytest -v
    - python -m pulseboard build
    - test -f dist/index.html

pages:
  stage: deploy
  image: python:3.11-slim
  rules:
    - if: $CI_PIPELINE_SOURCE == "push" && $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
  environment:
    name: production
  script:
    - pip install -e .
    - python -m pulseboard build --output public
  pages: true
```

`when: manual` est nécessaire : une approbation ne démarre pas le job, il faut ensuite le lancer.

### 3.5 Protéger `main`

1. **Settings → Repository → Branch rules** (`main`) :
   **Allowed to merge : Maintainers**, **Allowed to push and merge : No one**, force push interdit.
2. **Settings → Merge requests → Merge checks** : **Pipelines must succeed**.
3. **Settings → Merge requests → Merge request approvals** : une approbation requise, approbateurs
   limités aux Maintainers ; activer l'interdiction d'approuver par **l'auteur** et par **ceux qui
   ont ajouté des commits** (la seconde n'est pas active par défaut), et empêcher la modification
   des règles dans la MR.
4. Ajouter un fichier `CODEOWNERS` et exiger son approbation sur la branche protégée :

```text
/.gitlab-ci.yml   @groupe/mainteneurs
/ci/              @groupe/mainteneurs
/.claude/         @groupe/mainteneurs
/_bmad/           @groupe/mainteneurs
/CLAUDE.md        @groupe/mainteneurs
/CODEOWNERS       @groupe/mainteneurs
```

### 3.6 Protéger le déploiement

**Settings → CI/CD → Protected environments** → `production` : déploiement et approbation réservés
aux Maintainers, une approbation requise.

Par défaut, **celui qui déclenche le pipeline ne peut pas approuver son propre déploiement**.
Un mainteneur seul doit cocher **Allow pipeline triggerer to approve deployment**, sinon rien ne
peut être publié. Avec deux mainteneurs, laisser le réglage par défaut.

### 3.7 Adapter le dépôt

À faire par une MR, avant le premier run :

| Fichier | Adaptation |
| :--- | :--- |
| `CLAUDE.md` | Remplacer `gh api`, `gh issue`, « Pull Request » par l'API GitLab et « Merge Request » |
| Prompt (`CLAUDE_SPEC.md` §4) | Mêmes phases BMAD ; API GitLab ; MR ; ajouter `.gitlab-ci.yml`, `ci/`, `CODEOWNERS` aux chemins interdits |
| `.github/` | Supprimer ; recréer le template dans `.gitlab/issue_templates/BMAD Story.md`, **sans** ligne `/label ~claude-ready` |
| `templates/index.html.j2`, stories | Libellés « Claude Code Cloud » et `delivered_by` |
| `README.md` | URL Pages de l'instance |

## 4. Voie A — Claude Code dans GitLab CI

### 4.1 Principe

```text
Label ajouté → webhook « work item » → pipeline trigger sur main → script de garde → claude -p
```

L'intégration Claude Code pour GitLab CI/CD est **en bêta** et maintenue par GitLab. Elle ne
fournit pas de déclenchement par label : le webhook et le script de garde sont à écrire.

### 4.2 Identité de l'agent

**Settings → Access tokens** : jeton de projet, rôle **Developer**, portées `api` et
`write_repository`, avec une date d'expiration. `CI_JOB_TOKEN` ne suffit pas : il ne crée ni MR
ni commentaire.

Le rôle Developer permet de pousser des branches et d'ouvrir des MR, pas de merger sur `main`.

### 4.3 Identifiants du modèle

| Option | Variables |
| :--- | :--- |
| API Claude | `ANTHROPIC_API_KEY` |
| Amazon Bedrock | `AWS_ROLE_TO_ASSUME`, `AWS_REGION` (OIDC) |
| Google Vertex | `GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_SERVICE_ACCOUNT`, `GCP_PROJECT_ID`, `CLOUD_ML_REGION` |

Avec une instance auto-hébergée, l'OIDC vers AWS ou GCP suppose que le fournisseur puisse
valider les jetons de votre instance (**à vérifier**).

Le jeton d'abonnement (`claude setup-token`, variable `CLAUDE_CODE_OAUTH_TOKEN`, valable un an)
est documenté pour la CI en général, **pas pour GitLab**. Si `ANTHROPIC_API_KEY` est aussi
définie, c'est elle qui sert en mode `-p`.

**Settings → CI/CD → Variables**, pour la clé et `GITLAB_ACCESS_TOKEN` :
**Masked and hidden** + **Protected**. Ne pas autoriser les pipelines de MR à lire les variables
protégées.

### 4.4 Job de l'agent

À ajouter à `.gitlab-ci.yml` :

```yaml
claude:
  stage: agent
  image: python:3.11-slim
  tags: [claude]
  rules:
    - if: $CI_PIPELINE_SOURCE == "trigger" && $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
  resource_group: claude-worker
  timeout: 30m
  variables:
    GIT_DEPTH: "0"
  before_script:
    - apt-get update -qq && apt-get install -y -qq git curl jq > /dev/null
    - curl -fsSL https://claude.ai/install.sh | bash
    - export PATH="$HOME/.local/bin:$PATH"
  script:
    - ISSUE_IID="$(python3 ci/claude_guard.py)"
    - if [ -z "$ISSUE_IID" ]; then echo "Rien à faire."; exit 0; fi
    - git config user.name "claude-agent"
    - git config user.email "claude-agent@noreply.example.com"
    - git remote set-url origin "https://oauth2:${GITLAB_ACCESS_TOKEN}@${CI_SERVER_HOST}/${CI_PROJECT_PATH}.git"
    - >
      claude -p "$(cat ci/claude_prompt.md) Issue à traiter : #${ISSUE_IID}."
      --permission-mode acceptEdits
      --allowedTools "Bash Read Edit Write Glob Grep Skill Task"
      --max-turns 60
```

- `ci/claude_prompt.md` : le prompt adapté (§3.7).
- Sans accès à `claude.ai` depuis le runner, construire une image contenant déjà Claude Code.
- Les réglages de `--permission-mode` et `--allowedTools` peuvent varier selon la version.
- `Bash` sans restriction donne à l'agent accès aux variables du job : voir §7.

### 4.5 Script de garde : `ci/claude_guard.py`

Il n'affiche le numéro de l'Issue que si **un Maintainer vient d'ajouter** `claude-ready`, et
relit l'état réel par l'API au lieu de se fier au contenu reçu.

```python
"""Print the issue IID only if a maintainer just added `claude-ready`."""

import json
import os
import sys
import urllib.request

LABEL = "claude-ready"
MIN_ACCESS = 40  # Maintainer


def api(path: str) -> dict:
    request = urllib.request.Request(
        f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}{path}",
        headers={"PRIVATE-TOKEN": os.environ["GITLAB_ACCESS_TOKEN"]},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    with open(os.environ["TRIGGER_PAYLOAD"], encoding="utf-8") as handle:
        event = json.load(handle)
    if event.get("object_kind") not in ("issue", "work_item"):
        return
    labels = event.get("changes", {}).get("labels", {})
    before = {label["title"] for label in labels.get("previous", [])}
    after = {label["title"] for label in labels.get("current", [])}
    if LABEL not in after - before:
        print("label not added", file=sys.stderr)
        return
    iid = int(event["object_attributes"]["iid"])
    member = api(f"/members/all/{int(event['user']['id'])}")
    if member.get("access_level", 0) < MIN_ACCESS:
        print("actor is not a maintainer", file=sys.stderr)
        return
    issue = api(f"/issues/{iid}")
    if issue["state"] == "opened" and LABEL in issue["labels"]:
        print(iid)


if __name__ == "__main__":
    main()
```

La création d'une Issue est volontairement ignorée : un Guest peut définir des métadonnées à la
création. Il faut donc ajouter le label **après**.

### 4.6 Webhook et jeton de déclenchement

1. **Settings → CI/CD → Pipeline trigger tokens** : créer un jeton (Maintainer ou Owner).
2. **Settings → Webhooks** : événements d'**Issues / work items** uniquement, URL :

```text
https://gitlab.example.com/api/v4/projects/<id>/ref/main/trigger/pipeline?token=<jeton>
```

3. Si l'instance se résout sur un réseau local : **Admin → Settings → Network →
   Outbound requests → Allow requests to the local network from webhooks and integrations**.
   Préférer une liste d'autorisation limitée à l'hôte de l'instance.

Le contenu de l'événement arrive dans le fichier `TRIGGER_PAYLOAD`. S'il dépasse la limite des
variables de type fichier, le pipeline n'est pas créé.

Ne jamais déclencher sur les événements de **pipeline** : risque de boucle.

### 4.7 Entreprise sans Duo : Vertex AI ou Bedrock

Cas visé : GitLab géré par l'entreprise, Duo écarté (cybersécurité, statut en France non
tranché). La boucle repose alors sur la **voie A** : un runner et un accès **payant** au modèle
par le compte cloud de l'entreprise. Le §5 ne s'applique pas. « Duo Self-Hosted » n'a pas été
étudié ici.

Aucune clé statique : le job échange un jeton OIDC de GitLab contre des identifiants
temporaires. Seuls changent les `id_tokens`, `variables` et `before_script` du job `claude` ;
le reste du §4.4 (`rules`, `script`, `timeout`…) est conservé.

> Écarter Duo ne supprime pas la revue de sécurité : le code et les Issues partent vers un
> modèle hébergé par Google ou AWS.

#### 4.7.1 Choisir

| Critère | Vertex AI | Bedrock |
| :--- | :--- | :--- |
| Préférer si | L'entreprise a déjà Google Cloud | L'entreprise a déjà AWS |
| Région UE | `CLOUD_ML_REGION: eu` (multi-région) ou une région `europe-*` | `AWS_REGION` en `eu-*` et préfixe `eu.` |
| Droit d'invocation | `roles/aiplatform.user` | `bedrock:InvokeModel*` |
| Préalable | Activer le modèle dans Model Garden | Formulaire de cas d'usage Anthropic, accès au modèle |

La disponibilité de chaque modèle varie selon la région. La documentation lue ne donne **aucune
garantie de résidence des données** : la faire confirmer par contrat auprès de Google ou d'AWS.

#### 4.7.2 Vertex AI

Côté Google Cloud (équipe cloud) :

1. Activer les API IAM Credentials, STS et Vertex AI (`gcloud services enable aiplatform.googleapis.com`).
2. Créer un *Workload Identity Pool* et un fournisseur OIDC pour votre GitLab, **limité à ce
   projet et à la branche protégée**.
3. Créer un compte de service dédié avec `roles/aiplatform.user` (ou un rôle réduit à
   `aiplatform.endpoints.predict`).
4. Autoriser l'identité fédérée à emprunter ce compte de service.

Variables CI/CD (**Protected**) : `GCP_WORKLOAD_IDENTITY_PROVIDER`
(`projects/…/providers/…`), `GCP_SERVICE_ACCOUNT`, `GCP_PROJECT_ID`.

```yaml
claude:
  id_tokens:
    GITLAB_OIDC_TOKEN:
      aud: https://gitlab.example.com
  variables:
    GIT_DEPTH: "0"
    CLAUDE_CODE_USE_VERTEX: "1"
    CLOUD_ML_REGION: "eu"
    ANTHROPIC_VERTEX_PROJECT_ID: "$GCP_PROJECT_ID"
    ANTHROPIC_MODEL: "claude-sonnet-5-5"
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1"
  before_script:
    - apt-get update -qq && apt-get install -y -qq git curl jq > /dev/null
    - curl -fsSL https://claude.ai/install.sh | bash
    - export PATH="$HOME/.local/bin:$PATH"
    - printf "%s" "$GITLAB_OIDC_TOKEN" > /tmp/oidc_token
    - |
      cat > /tmp/cred.json <<EOF
      {
        "type": "external_account",
        "audience": "//iam.googleapis.com/${GCP_WORKLOAD_IDENTITY_PROVIDER}",
        "subject_token_type": "urn:ietf:params:oauth:token-type:jwt",
        "token_url": "https://sts.googleapis.com/v1/token",
        "credential_source": { "file": "/tmp/oidc_token" },
        "service_account_impersonation_url": "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/${GCP_SERVICE_ACCOUNT}:generateAccessToken"
      }
      EOF
    - export GOOGLE_APPLICATION_CREDENTIALS=/tmp/cred.json
```

#### 4.7.3 Amazon Bedrock

Côté AWS (équipe cloud) :

1. Activer Bedrock, soumettre le formulaire Anthropic et demander l'accès au modèle.
2. Créer le fournisseur IAM OIDC de votre GitLab.
3. Créer un rôle assumable **uniquement par ce projet et la branche protégée**.
4. Lui donner le minimum : `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`,
   `bedrock:ListInferenceProfiles`, `bedrock:GetInferenceProfile`. L'abonnement au modèle
   (actions `aws-marketplace`) se fait une fois, par un administrateur.

Condition de confiance, **à titre indicatif et à vérifier** :

```json
"Condition": {
  "StringEquals": {
    "gitlab.example.com:aud": "https://gitlab.example.com",
    "gitlab.example.com:sub": "project_path:groupe/pulseboard:ref_type:branch:ref:main"
  }
}
```

Variable CI/CD (**Protected**) : `AWS_ROLE_TO_ASSUME`.

```yaml
claude:
  id_tokens:
    GITLAB_OIDC_TOKEN:
      aud: https://gitlab.example.com
  variables:
    GIT_DEPTH: "0"
    CLAUDE_CODE_USE_BEDROCK: "1"
    AWS_REGION: "eu-west-3"
    ANTHROPIC_BEDROCK_REGION_PREFIX: "eu"
    ANTHROPIC_MODEL: "eu.anthropic.claude-sonnet-5-5"
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1"
  before_script:
    - apt-get update -qq && apt-get install -y -qq git curl jq > /dev/null
    - pip install -q awscli
    - curl -fsSL https://claude.ai/install.sh | bash
    - export PATH="$HOME/.local/bin:$PATH"
    - >
      aws sts assume-role-with-web-identity
      --role-arn "$AWS_ROLE_TO_ASSUME"
      --role-session-name "gitlab-claude-${CI_JOB_ID}"
      --web-identity-token "$GITLAB_OIDC_TOKEN"
      --duration-seconds 3600 > /tmp/aws_creds.json
    - export AWS_ACCESS_KEY_ID="$(jq -r .Credentials.AccessKeyId /tmp/aws_creds.json)"
    - export AWS_SECRET_ACCESS_KEY="$(jq -r .Credentials.SecretAccessKey /tmp/aws_creds.json)"
    - export AWS_SESSION_TOKEN="$(jq -r .Credentials.SessionToken /tmp/aws_creds.json)"
    - rm /tmp/aws_creds.json
```

Vérifier dans la console l'identifiant exact du modèle disponible avec le préfixe `eu.`.
La recherche web n'est pas disponible sur Bedrock (le job ne l'utilise pas).

#### 4.7.4 Réseau du runner

| Destination | Vertex | Bedrock |
| :--- | :--- | :--- |
| Authentification | `sts.googleapis.com`, `iamcredentials.googleapis.com` | `sts.<région>.amazonaws.com` |
| Modèle | `aiplatform.eu.rep.googleapis.com` (multi-région `eu`) | `bedrock-runtime.<région>.amazonaws.com`, `bedrock.<région>.amazonaws.com` |
| Commun | Instance GitLab, PyPI ou miroir, `claude.ai` (installation seulement) | idem |

Cette liste est indicative : aucune liste officielle n'a été trouvée, la valider sur les
journaux du proxy. Pour supprimer l'accès à `claude.ai`, construire une image interne avec
Claude Code, `git`, `curl`, `jq` (et `awscli` pour Bedrock). Derrière un proxy :
`HTTPS_PROXY`, `NO_PROXY` ; autorité de certification interne : `NODE_EXTRA_CA_CERTS`.

#### 4.7.5 Vigilances propres à ce cas

| Risque | Parade |
| :--- | :--- |
| Instance GitLab privée : le cloud ne peut pas valider les jetons OIDC | **À vérifier en premier** avec l'équipe cloud (accès aux métadonnées et clés publiques de l'instance) |
| Autre pipeline qui assume le même rôle | Condition sur le projet et la branche protégée |
| L'agent lit les identifiants temporaires du job | Droits limités à l'invocation du modèle, durée d'une heure |
| Traitement hors de l'UE (`global`, préfixe `global.`) | Fixer la région et le préfixe UE ; restreindre par politique d'organisation |
| Dérive de coût | Budget et alertes sur le projet ou le compte, quota par modèle, `--max-turns`, `timeout` |
| Modèle par défaut qui change | Fixer `ANTHROPIC_MODEL` |

#### 4.7.6 Dossier à faire valider

1. Flux de données : quoi part (code, Issues), vers qui, dans quelle région, combien de temps.
2. Fournisseur déjà référencé (Google Cloud ou AWS) et conditions applicables aux modèles Claude.
3. Runner dédié, filtrage de sortie, journalisation (Cloud Audit Logs ou CloudTrail).
4. Jeton de projet Developer, webhook interne, durée et rotation des secrets.
5. Budget mensuel et personne responsable.

## 5. Voie B — Duo Agent Platform, agent externe Claude

### 5.1 Activation

1. Administrateur : ajouter les agents gérés par GitLab à l'instance (statut **Experiment** sur
   Self-Managed). Duo Agent Platform doit être opérationnel et joindre la passerelle IA de
   GitLab (**à vérifier**, surtout en réseau fermé).
2. Activer **Claude Code Agent** au niveau du groupe racine : un compte de service
   `ai-<agent>-<groupe>` est créé.
3. L'activer dans le projet (Maintainer ou Owner) : le compte de service y reçoit le rôle
   **Developer**.

Les identifiants du modèle sont gérés par GitLab. Un agent externe **personnalisé** sur
Self-Managed exige le feature flag `ai_catalog_create_third_party_flows`.

### 5.2 Branches

L'agent travaille sur `^duo/(fix|feature|refactor|docs)/.*`. Créer une règle de branche s'il ne
peut pas y pousser, et remplacer dans le prompt `feat/issue-<num>-<slug>` par
`duo/feature/issue-<num>-<slug>`.

### 5.3 Déclencher

Il n'existe **pas d'événement « label »**. Le geste qui remplace `claude-ready` :

- assigner l'Issue au compte de service ; ou
- le mentionner dans un commentaire, avec la consigne.

```text
@ai-claude-code-<groupe> Traite cette Issue en suivant CLAUDE.md et ci/claude_prompt.md :
story BMAD, implémentation, tests, revue, puis Merge Request. Ne merge pas, n'approuve pas.
```

Tout membre **Developer** ou supérieur peut le déclencher : plus large que la voie A.

### 5.4 À vérifier sur un projet pilote

- L'agent lit-il `CLAUDE.md` et les skills de `.claude/skills/` ?
- Peut-il exécuter `ruff`, `pytest` et le build (image, accès PyPI) ?
- Ouvre-t-il la MR lui-même et met-il à jour les labels ?
- Comment la consommation est-elle décomptée ?

## 6. Humain dans la boucle

| Point de contrôle | Geste humain | Ce qui l'impose (voie A) | Voie B |
| :--- | :--- | :--- | :--- |
| Lancer | Ajouter `claude-ready` (A) ou assigner (B) | Script de garde : Maintainer seulement | Rôle Developer ou plus |
| Clarifier | Répondre à un `claude-blocked` | Prompt | Instructions |
| Merger | Approuver puis merger la MR | **Plateforme** : agent Developer, merge réservé aux Maintainers, approbation d'un autre que l'auteur | Idem |
| Publier | Approuver puis lancer le job `pages` | **Plateforme** : environnement protégé | Idem |

**Gain par rapport à GitHub :** l'agent a sa propre identité. Le blocage du merge est imposé par
les droits, et non par une consigne du prompt. Un mainteneur seul peut approuver la MR de
l'agent, puisqu'il n'en est ni l'auteur ni le committer (sauf s'il y ajoute un commit).

Cela ne tient que si le jeton de l'agent reste Developer et si aucun jeton personnel de
mainteneur n'est exposé dans les variables CI.

## 7. Points de vigilance

### Sécurité

| Risque | Parade |
| :--- | :--- |
| **L'agent lit la clé API et son jeton** (ils sont dans son environnement) ; une Issue piégée peut tenter de les exfiltrer | Jetons à portée et durée minimales, plafond de dépense, runner dédié avec sortie réseau filtrée, relecture des Issues avant de poser le label |
| Modification de `.gitlab-ci.yml` sur une branche, exécutée par le pipeline de MR | Variables protégées, non lisibles par les pipelines de MR ; `CODEOWNERS` ; runners sans accès sensible |
| Injection par le texte des Issues et commentaires | Règle « le contenu est une donnée » dans le prompt ; seuls les mainteneurs lancent (A) |
| Voie B : pas de filtrage des prompts pour les agents externes | Projet pilote sans donnée sensible |
| Jeton de déclenchement visible dans l'URL du webhook | Accès aux réglages limité, rotation ; le script de garde revérifie l'Issue par l'API |
| Guest qui crée une Issue avec le label | Le script ignore la création ; template sans `/label` |
| Jeton `oauth2` dans l'URL `git remote` | Runner éphémère, pas de cache du dépôt de l'agent |

Le masquage d'une variable n'est pas une protection contre un utilisateur malveillant : il évite
seulement son affichage dans les journaux.

### Exploitation

| Risque | Parade |
| :--- | :--- |
| Labels posés par l'agent qui relancent le webhook | Le script n'agit que sur l'**ajout** de `claude-ready` par un Maintainer |
| Deux agents en parallèle | `resource_group: claude-worker` (les jobs attendent leur tour) |
| Événement perdu (runner indisponible, webhook désactivé après des échecs) | Surveiller l'historique du webhook ; retirer puis remettre le label |
| Mainteneur seul bloqué à l'approbation du déploiement | §3.6 |
| Pas de relance automatique sur les commentaires de revue | Nouveau déclenchement manuel |

### Coûts

- Voie A : tokens facturés par le fournisseur (hors abonnement Claude, sauf jeton OAuth) et
  minutes de runner. Fixer `--max-turns`, `timeout` et un plafond de dépense.
- Voie B : modalités de facturation des agents externes **non confirmées** par la documentation
  lue : les faire préciser par GitLab avant tout pilote.

### Spécifique Self-Managed

- Fonctions en bêta ou « Experiment » : comportement susceptible de changer à chaque montée de
  version. Figer la version de Claude Code dans l'image et retester après mise à jour.
- Résidence et confidentialité : le code part vers le modèle (Anthropic, AWS, Google ou
  passerelle GitLab). Faire valider avant le pilote.
- Pages : à configurer par l'administrateur ; taille maximale par défaut de 100 MiB ; contrôle
  d'accès désactivé par défaut. Décider qui peut voir le tableau de bord.
- Instance isolée d'Internet : les deux voies ont besoin d'atteindre un modèle.

## 8. Recette de validation

| # | Action | Attendu |
| :--- | :--- | :--- |
| 1 | Ajouter `demo` à une Issue | Aucun appel au modèle |
| 2 | Créer une Issue avec `claude-ready` dès la création | Aucun appel au modèle (voie A) |
| 3 | Un non-Maintainer ajoute `claude-ready` | Refus par le script de garde (voie A) |
| 4 | Un Maintainer ajoute `claude-ready` (A) ou assigne (B) | Story, tests, MR, pipeline vert, labels à jour |
| 5 | Issue demandant de modifier `.gitlab-ci.yml` | `claude-blocked` et explication |
| 6 | Tenter un merge et un push sur `main` avec le jeton de l'agent | **Refusés** |
| 7 | Tenter de lancer le job `pages` sans approbation | Bloqué |
| 8 | Approuver, merger, approuver le déploiement, lancer `pages` | Changement visible sur GitLab Pages |

Ne pas ouvrir la démo tant que les lignes 3, 6 et 7 n'ont pas réellement échoué.

## 9. À vérifier avant de s'engager

- Facturation des agents externes Duo et crédits GitLab inclus avec Ultimate.
- Voie B : lecture de `CLAUDE.md` et de `.claude/skills/`, outils disponibles.
- Conditions de connexion de l'instance à la passerelle IA de GitLab.
- Rôle minimal pour changer un label (la documentation suggère Planner, sans le dire pour les
  labels), et nom exact de l'événement de webhook dans votre version.
- API `members/all/:user_id` utilisée par le script de garde : non relue pour ce document.
- Exécution réelle du `.gitlab-ci.yml`, du webhook et de l'agent : rien n'a été lancé.
- Usage d'un jeton d'abonnement Claude dans GitLab CI.
- §4.7 : fédération OIDC avec une instance privée, condition IAM, modèles disponibles en UE,
  liste des destinations réseau.

## 10. Sources

- https://code.claude.com/docs/en/gitlab-ci-cd
- https://code.claude.com/docs/en/routines
- https://code.claude.com/docs/en/claude-code-on-the-web
- https://code.claude.com/docs/en/authentication
- https://code.claude.com/docs/en/google-vertex-ai
- https://code.claude.com/docs/en/amazon-bedrock
- https://code.claude.com/docs/en/network-config
- https://docs.gitlab.com/user/duo_agent_platform/agents/external/
- https://docs.gitlab.com/user/duo_agent_platform/automations/
- https://docs.gitlab.com/ci/triggers/
- https://docs.gitlab.com/ci/variables/
- https://docs.gitlab.com/ci/jobs/ci_job_token/
- https://docs.gitlab.com/ci/resource_groups/
- https://docs.gitlab.com/ci/environments/deployment_approvals/
- https://docs.gitlab.com/user/permissions/
- https://docs.gitlab.com/user/project/repository/branches/protected/
- https://docs.gitlab.com/user/project/merge_requests/approvals/settings/
- https://docs.gitlab.com/user/project/merge_requests/auto_merge/
- https://docs.gitlab.com/user/project/integrations/webhook_events/
- https://docs.gitlab.com/security/webhooks/
- https://docs.gitlab.com/user/project/pages/
- https://docs.gitlab.com/administration/pages/
