# Proposed final academic PDF report — STRUCTURE FOR APPROVAL

> **Do not generate the PDF until the user approves this chapter structure.**
>
> Proposed report language: **French** (matching the original CDC), preserving English names of DevSecOps tools, commands and metrics. Proposed working title:
>
> **Conception et mise en œuvre d'une plateforme DevSecOps de sécurisation et de supervision d'un Webmail**
>
> Subtitle: **Intégration CI/CD, analyse de sécurité, observabilité, gestion des incidents et comparaison au cahier des charges initial**
>
> Evidence and project state: **10 décembre 2026**. Target: **approximately 35–45 pages of body text**, plus appendices/screenshots if needed. Scope: academic technical report with explicit partial/missing CDC items, not a security audit certification.

## Front matter

- Page de garde: institution, student, supervision (only confirmed details; do not invent academic affiliations or supervisors), academic year, project title.
- Remerciements (optional).
- Résumé français / Abstract anglais / Mots-clés (DevSecOps, AppSec, Observability, Webmail, SIEM-style log analysis, CI/CD).
- Table des matières; liste des figures/tables; glossaire des abréviations.

## Chapter 1 — Introduction générale (2 pages)

1. Contexte des applications Web, DevSecOps et exploitation.
2. Problématique: silos entre contrôles de sécurité, disponibilité et performances.
3. Objectifs du projet et périmètre de laboratoire.
4. Démarche et organisation du rapport.

## Chapter 2 — Analyse du cahier des charges initial (3 pages)

1. Présentation du CDC original (3 pages) et distinction avec le TP d'observabilité ShopFlow.
2. Objectifs attendus et architecture en 3 blocs.
3. Tableau des 12 besoins fonctionnels.
4. Scénarios de validation 1 à 10 et huit livrables attendus.
5. Hypothèses, contraintes, critères d'acceptation.

## Chapter 3 — Étude des solutions et choix technologiques (4–5 pages)

1. Webmail Roundcube + GreenMail: justification.
2. Docker Compose et isolation réseau.
3. GitHub Actions, Semgrep, Gitleaks, Trivy, OWASP ZAP.
4. Prometheus + Blackbox Exporter + Grafana.
5. Toxiproxy, Loki, collecteur Python, systemd, Slack.
6. Avantages/limites et décisions de conception.

## Chapter 4 — Conception et architecture technique (4–5 pages)

1. Schéma global: chaîne CI vs application/test vs télémétrie/alerting.
2. Schéma détaillé des conteneurs, réseaux, ports et volumes.
3. Flux de données: SMTP/IMAP, sondes HTTP, push logs, alertes.
4. Modèle de confiance, limites localhost et gestion des secrets.
5. Reproductibilité et limites des services créés dans Grafana UI.

## Chapter 5 — Réalisation du laboratoire Webmail et durcissement (3–4 pages)

1. Images Docker, fichiers Compose et déploiement.
2. Connexion Roundcube/GreenMail en réseau isolé.
3. En-têtes HTTP, PHP et CSP; contraintes de compatibilité.
4. Validation du Webmail et risques non corrigés.

## Chapter 6 — Mise en place de la chaîne DevSecOps (4–5 pages)

1. Flux GitHub commit/PR.
2. SAST Semgrep et secret scanning Gitleaks.
3. Scan Trivy image conteneur et base de vulnérabilités.
4. ZAP baseline passive; différence avec scan authentifié.
5. Rapports/artefacts CI et interprétation des résultats.
6. Politique de blocage: ce qui existe et ce qui reste à faire.

## Chapter 7 — Observabilité, centralisation des journaux et alerting (5–6 pages)

1. Blackbox → Prometheus: disponibilité et latence.
2. Dashboard Grafana: état, temps de réponse, historique.
3. Simulation d'incidents: arrêt, flapping, Toxiproxy 2000 ms.
4. Loki: ingestion, requêtes, rétention, stockage.
5. Collecteur Python Docker CLI et service systemd persistant.
6. Règles Grafana et notifications Slack FIRING/RESOLVED.
7. Limites: pas de CPU/RAM, traces distribuées ou vraie mesure RUM.

## Chapter 8 — Scénarios de test et résultats expérimentaux (4–5 pages)

1. Méthodologie et environnement matériel/logiciel.
2. Tests de disponibilité et de rétablissement.
3. Tests de latence contrôlée.
4. Démonstration métriques ↔ logs ↔ notifications.
5. Résultat des **16 tests locaux réussis** (tel que signalé par l'utilisateur).
6. Statut du CI et lecture des rapports scanners, avec captures datées.
7. Limites des tests non encore réalisés (charge, scan authentifié, traçage).

## Chapter 9 — Analyse de sécurité et gestion des risques (3–4 pages)

1. Surface d'attaque du lab.
2. Résultat Trivy historique (4 Critical, 340 High) et nuance base vs image dérivée.
3. Problèmes Semgrep autour du HTTP local / urllib.
4. Warnings ZAP et compromis CSP.
5. Risque de divulgation via logs, politiques de secrets et données synthétiques.
6. Registre de risques, traitements et recommandations sans dissimulation des écarts.

## Chapter 10 — Écarts avec le cahier des charges et valeur ajoutée (4–5 pages)

1. **Tableau complet**: 12 besoins fonctionnels et statut final (fait/partiel/non fait).
2. **Tableau de validation**: 10 scénarios attendus vs exécutés.
3. **Tableau des livrables**: 8 attendus vs disponibles.
4. Fonctionnalités ajoutées: chaos tests, Toxiproxy, log shipper, Slack, scripts et 16 checks.
5. Justification des écarts techniques, contraintes, risques et priorités.
6. Synthèse de conformité sans pourcentage arbitraire.

## Chapter 11 — Limites, améliorations et perspectives (2–3 pages)

- SCA/SBOM et image dérivée rescannée.
- Gravité CVE → politique de release gates.
- Authenticated ZAP et tests d'accès.
- Charge k6/JMeter, CPU/RAM exporter, RUM et traces OpenTelemetry.
- Provisioning sécurisé Grafana alerts/Slack.
- Robustesse du collector, suppression des secrets, version pinning et monitoring hôte.
- Évolution vers pipeline CD de test plus autonome.

## Conclusion générale (1 page)

- Synthèse des objectifs réellement atteints.
- Retours techniques et limites.
- Perspectives orientées DevSecOps, AppSec et Observability.

## Annexes — evidence and reproducibility

A. Captures anonymisées: Grafana dashboard, Prometheus queries, Loki logs, Slack notifications.
B. CI GitHub Actions: captures d'exécution, statuts, Semgrep/Trivy/ZAP/Gitleaks (no private credentials).
C. Console systemd, Loki ready, Docker ps, docker compose config, 16/16 local suite.
D. Diagrammes d'architecture et flux.
E. Extraits de configuration utiles et scripts de scénarios (short, referenced, not full redundant source dumps).
F. Matrice intégrale CDC avec traçabilité aux preuves.
G. Glossaire, sources, versions et lien GitHub.

## Proposed presentation and quality rules

- Formal A4 academic layout; navy/blue neutral accents; readable 10.5–11 pt body, numbered headings and captions.
- Figures/screenshots with source, context and dates; no fake screenshots or unsupported test numbers.
- Table columns always wrap properly; include reference to actual repo file or measured observation.
- Distinguish **CDC requirement**, **implementation**, **proof**, **limitation**, **planned work**.
- Remove usernames, webhook tokens, passwords, mail contents and other sensitive details from screenshots.
- Never present the 16/16 smoke tests as a substitute for full security testing.
- Do not generate PDF before structure approval.

## Items to confirm before generating

- Report language: default **French**; English or bilingual if requested.
- Official institutional cover details, supervisor names and logo: only include user-confirmed metadata.
- Preferred length and whether annexes should contain full anonymized screenshots.
