# CLAUDE_DEPLOY.md — Configurer PulseBoard (GitHub × Claude Code)

Procédure complète pour passer du projet local à la boucle « Issue → Pull Request → GitHub Pages ».
La spécification et le prompt de la routine sont dans `CLAUDE_SPEC.md`.

Appliquée le 19/12/2026 sur `tonyriyanto/pulseboard-claude-bmad-demo`. L'état réel est au §8 :
**la boucle complète est validée (PR #2 mergée, site redéployé), après le correctif CI du §7.**

## Sommaire

0. [Prérequis](#0-prérequis)
1. [Vérifications locales](#1-vérifications-locales)
2. [Dépôt et commit initial](#2-dépôt-et-commit-initial)
3. [Configuration GitHub](#3-configuration-github)
4. [Claude GitHub App](#4-claude-github-app)
5. [Routine Claude Code](#5-routine-claude-code)
6. [Test de bout en bout](#6-test-de-bout-en-bout)
7. [Dépannage](#7-dépannage)
8. [État constaté](#8-état-constaté-au-19122026)

Dans les commandes, adapter `OWNER` puis exécuter dans le même terminal (Bash) :

```bash
OWNER=tonyriyanto
REPO=$OWNER/pulseboard-claude-bmad-demo
```

## 0. Prérequis

| Élément | Détail |
| :--- | :--- |
| Abonnement Claude | Pro, Max, Team ou Enterprise, avec Claude Code sur le web. Aucune clé API. |
| Compte GitHub | Droits admin sur le dépôt. Dépôt **public** pour Pages sur le plan gratuit. |
| `git`, `gh` | `gh auth login` effectué. Une version ancienne de `gh` suffit : tout passe par `gh api`. |
| Python | **3.11 ou plus** (`uv venv -p 3.11` si le système est en 3.10). |

## 1. Vérifications locales

```bash
uv venv -p 3.11 .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
ruff check .
pytest -v
python -m pulseboard build      # génère dist/index.html
```

Attendu sur le socle : `ruff` sans erreur, 9 tests passants, `dist/index.html` présent.

## 2. Dépôt et commit initial

### 2.1 Protéger son adresse email

Un commit dans un dépôt public expose l'email de son auteur.

1. Sur https://github.com/settings/emails, cocher **Keep my email addresses private**.
2. Configurer le dépôt local avec l'adresse `noreply` :

```bash
ID=$(gh api user --jq .id)
git config user.email "$ID+$OWNER@users.noreply.github.com"
```

### 2.2 Vérifier ce qui sera publié

```bash
git status --short -uall | less
git ls-files -co --exclude-standard -z | xargs -0 grep -nIE \
  'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|sk-ant-|AKIA[0-9A-Z]{16}|PRIVATE KEY'
```

La seconde commande ne doit rien afficher.

### 2.3 Créer le dépôt et pousser

```bash
gh repo create $REPO --public            # à sauter si le dépôt vide existe déjà
git add -A
git commit -m "chore: initial commit - PulseBoard MVP with BMAD-METHOD v7.2.1"
git remote add origin https://github.com/$REPO.git
git push -u origin main
```

C'est le seul push direct sur `main` : ensuite, tout passe par une Pull Request.

## 3. Configuration GitHub

### 3.1 GitHub Pages

Interface : **Settings → Pages → Source : GitHub Actions**, puis
**Actions → Deploy PulseBoard to GitHub Pages → Run workflow** sur `main`.

En ligne de commande :

```bash
gh api -X POST repos/$REPO/pages -f build_type=workflow
gh api -X POST repos/$REPO/actions/workflows/pages.yml/dispatches -f ref=main
```

Contrôle : `https://OWNER.github.io/pulseboard-claude-bmad-demo/` répond en HTTP 200.
`pages.yml` déclare ses propres permissions : aucun réglage global des Actions n'est nécessaire.

### 3.2 Labels

| Label | Couleur | Rôle |
| :--- | :--- | :--- |
| `claude-ready` | `0E8A16` | Déclenche la routine |
| `claude-in-progress` | `FBCA04` | Issue prise en charge |
| `claude-pr-opened` | `1D76DB` | PR ouverte |
| `claude-blocked` | `B60205` | Action humaine requise |
| `bmad-story` | `5319E7` | Story BMAD |
| `demo` | `C5DEF5` | Démo, ne déclenche aucun travail |

```bash
for l in "claude-ready|0E8A16|Issue prête pour la routine Claude" \
         "claude-in-progress|FBCA04|Claude travaille dessus" \
         "claude-pr-opened|1D76DB|Pull Request ouverte par Claude" \
         "claude-blocked|B60205|Claude bloqué, action humaine requise" \
         "bmad-story|5319E7|Story BMAD" \
         "demo|C5DEF5|Démo, ne déclenche aucun travail"; do
  IFS='|' read -r n c d <<<"$l"
  gh api repos/$REPO/labels -f name="$n" -f color="$c" -f description="$d" --jq .name
done
```

### 3.3 Protection de `main` (ruleset)

Interface : **Settings → Rules → Rulesets → New branch ruleset**

1. Nom `protect-main`, **Enforcement status : Active**.
2. **Bypass list** : vide.
3. **Target branches → Include default branch**.
4. **Require a pull request before merging**, approbations : **0** (un mainteneur seul ne peut
   pas approuver sa propre PR).
5. **Require status checks to pass → Add checks** : `test-and-build`.
6. **Restrict deletions** et **Block force pushes** cochés.

En ligne de commande :

```bash
gh api -X POST repos/$REPO/rulesets --input - <<'EOF'
{"name":"protect-main","target":"branch","enforcement":"active","bypass_actors":[],
 "conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},
 "rules":[
  {"type":"deletion"},
  {"type":"non_fast_forward"},
  {"type":"pull_request","parameters":{"required_approving_review_count":0,
    "dismiss_stale_reviews_on_push":false,"require_code_owner_review":false,
    "require_last_push_approval":false,"required_review_thread_resolution":false}},
  {"type":"required_status_checks","parameters":{"strict_required_status_checks_policy":false,
    "required_status_checks":[{"context":"test-and-build"}]}}
 ]}
EOF
```

GitHub a ajouté de lui-même `require_extra_approval_for_unattributed_changes: true` au ruleset.
Son effet sur les PR de la routine n'est pas vérifié : si un merge réclame une approbation
impossible à donner, regarder ce réglage.

### 3.4 Humain dans la boucle : valider le déploiement

**Settings → Environments → github-pages → Required reviewers** : ajouter le mainteneur.
Laisser **Prevent self-review** décoché quand il est seul.

```bash
ID=$(gh api user --jq .id)
gh api -X PUT repos/$REPO/environments/github-pages --input - <<EOF
{"prevent_self_review":false,"reviewers":[{"type":"User","id":$ID}],
 "deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}
EOF
```

Chaque déploiement passe alors en `waiting` : **Actions → le run → Review deployments →
Approve and deploy**.

| Point de contrôle | Geste humain | Ce qui l'impose |
| :--- | :--- | :--- |
| Lancer | Poser `claude-ready` | GitHub : seuls les collaborateurs étiquettent |
| Clarifier | Répondre à un `claude-blocked` | Prompt de la routine |
| Merger | Relire puis merger | Ruleset (PR + CI) ; interdiction de merger dans le prompt |
| Publier | Approuver le déploiement | Environnement `github-pages` |

**Limite :** la routine agit avec l'identité GitHub du mainteneur. Avec 0 approbation
requise, GitHub ne l'empêche pas techniquement de merger ; seul le prompt l'interdit. Le
comportement du proxy cloud face à un merge ou à une approbation de déploiement n'est pas
vérifié. Pour un verrou strict : un second compte relecteur, avec au moins une approbation.

## 4. Claude GitHub App

Étape **manuelle**, dans le navigateur.

1. Ouvrir https://github.com/apps/claude/installations/select_target.
2. Choisir le compte propriétaire du dépôt.
3. **Only select repositories** → `pulseboard-claude-bmad-demo`.
4. **Install**.

`/web-setup` donne l'accès pour cloner, mais n'installe pas l'App et n'active pas les événements.
Sans l'App, la création du déclencheur échoue avec `github_app_not_installed`.

## 5. Routine Claude Code

### 5.1 Création dans l'interface

Sur https://claude.ai/code/routines → **New** (la documentation parle aussi de
*scheduled tasks*) :

| Champ | Valeur |
| :--- | :--- |
| Name | `PulseBoard BMAD Worker` |
| Repository | `OWNER/pulseboard-claude-bmad-demo` |
| Environment | `Default` |
| Model | `claude-sonnet-5-5` |
| Trigger | **GitHub event** → Issue, action `labeled` |
| Schedule | aucun |
| Prompt | le bloc de `CLAUDE_SPEC.md` §4, en entier |
| Advanced settings → Connectors | tout retirer |

### 5.2 Variante depuis Claude Code (méthode utilisée ici)

Demander : « crée la routine de `CLAUDE_SPEC.md` §3, déclenchée par `issues.labeled` avec le
filtre `claude-ready`, sans connecteurs ». Claude Code crée la tâche, puis lui attache le
déclencheur GitHub. L'App du §4 doit être installée avant le déclencheur.

Le filtre par label a été accepté par l'API, alors que la documentation ne décrit les filtres
que pour les Pull Requests. Il évite de lancer une session pour `demo` ou `bmad-story` seuls.
Un déclencheur ne se modifie ou ne se supprime que depuis la page de la routine.

### 5.3 Environnement cloud

- `uv`, `pip`, `pytest` et `ruff` sont préinstallés d'après la documentation : le
  `pip install uv` prévu au §3 de la spécification n'est pas nécessaire.
- `gh issue` et `gh pr` sont refusés en session cloud : le prompt impose `gh api` (REST).
- La session ne voit que le contenu du dépôt Git, rien du poste local.
- Les commits et PR portent l'identité GitHub de l'utilisateur.

### 5.4 Limites

- Routines en *research preview* : écrans et limites peuvent changer.
- L'usage est décompté de l'abonnement.
- Les événements GitHub ont des plafonds horaires ; au-delà ils sont perdus : **Run now**.
- Les labels posés par la routine peuvent lancer une seconde session, qui constate que
  l'Issue est prise et s'arrête sans rien modifier.

## 6. Test de bout en bout

1. Créer une Issue (template **BMAD Story**) avec des critères d'acceptation précis.
2. Poser **ensuite** le label `claude-ready`, seul.
3. Suivre la session sur la page de la routine.
4. Vérifier : branche `feat/issue-<num>-<slug>`, story, tests, PR, label `claude-pr-opened`,
   commentaire sur l'Issue.
5. Vérifier le check `test-and-build` sur la PR.
6. Merger, approuver le déploiement (§3.4), puis contrôler le site.

En ligne de commande :

```bash
N=$(gh api repos/$REPO/issues -f title="[BMAD] Mon évolution" -F body=@issue.md --jq .number)
echo '{"labels":["claude-ready"]}' | gh api repos/$REPO/issues/$N/labels --input -
```

## 7. Dépannage

| Symptôme | Cause probable | Action |
| :--- | :--- | :--- |
| `github_app_not_installed` | App absente | §4 |
| Aucune session après le label | Label absent, plafond atteint ou routine désactivée | Page de la routine, **Run now** |
| Push ou PR sans aucun run Actions | **Non identifiée** (dépôt neuf) | **Settings → Actions → General** : désactiver puis réactiver Actions, puis pousser un commit (un commit vide suffit) |
| PR `blocked` | Check `test-and-build` absent ou en échec | Résoudre la CI, ne pas contourner le ruleset sans le décider |
| `unknown command "label" for "gh"` | `gh` ancien | Utiliser `gh api` |
| `gh api -f 'labels[]=…'` échoue | `gh` ancien | Passer le JSON avec `--input -` |
| `requires a different Python` | Python < 3.11 | `uv venv -p 3.11 .venv` |

## 8. État constaté au 19/12/2026

| Élément | État |
| :--- | :--- |
| Dépôt, commit initial, 6 labels | Fait |
| GitHub Pages | Déployé par lancement manuel du workflow, HTTP 200 |
| Ruleset `protect-main` | Actif, sans contournement |
| Claude GitHub App | Installée |
| Validation humaine du déploiement | Activée le 20/12/2026, après la PR #2 ; un run en attente observé |
| Routine et déclencheur `issues.labeled` | Actifs |
| Issue #1 → PR #2 (score de santé) | PR ouverte en environ une minute, `QA GATE: PASS`, 12 tests |
| CI sur Pull Request | Aucun run au départ ; **verte** après réactivation d'Actions et nouveau commit |
| CI et Pages sur push de `main` | Déclenchés seuls après le merge, verts |
| Merge de la PR #2 et redéploiement | Faits : Issue #1 fermée, « 88/100 » et STORY-002 en ligne |

Sans effet : fermer puis rouvrir la PR, réactiver le seul workflow CI, pousser un commit vide.
Ce qui a précédé le premier run : désactiver puis réactiver Actions sur tout le dépôt, puis pousser.

```bash
gh api -X PUT repos/$REPO/actions/permissions -F enabled=false
gh api -X PUT repos/$REPO/actions/permissions -F enabled=true -f allowed_actions=all
git commit --allow-empty -m "ci: retrigger" && git push      # sur la branche de la PR
```

La PR #2 n'attendait aucune revue (`reviewDecision` vide) : seul le check requis manquait.
