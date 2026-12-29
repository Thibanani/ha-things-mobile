# Things Mobile pour Home Assistant

Intégration personnalisée qui affiche dans Home Assistant le crédit et la consommation de vos cartes SIM [Things Mobile](https://www.thingsmobile.com).

Elle ne fait que **lire** vos données : elle ne peut ni recharger, ni bloquer, ni désactiver une SIM.

> Projet non officiel, sans lien avec Things Mobile. Le nom et le logo appartiennent à Things Mobile.

## Capteurs

**Un appareil « Things Mobile »** pour le compte :

- Crédit

**Un appareil par SIM** (les nouvelles SIM sont ajoutées automatiquement) :

- Données restantes
- Consommation du jour
- Consommation du mois
- Statut
- Dernière connexion
- Forfait

## Installation

Il faut Home Assistant 2025.8 ou plus récent.

### Avec HACS

1. Dans **HACS → ⋮ → Dépôts personnalisés**, ajoutez `https://github.com/Thibanani/ha-things-mobile` avec le type **Intégration**.
2. Ouvrez **Things Mobile** dans HACS et téléchargez l'intégration.
3. Redémarrez Home Assistant.

### À la main

Copiez le dossier `custom_components/things_mobile` dans le dossier `custom_components` de votre configuration, puis redémarrez Home Assistant.

## Configuration

1. Créez un jeton API dans la section **Profil** du portail Things Mobile.
2. Dans Home Assistant, ouvrez **Paramètres → Appareils et services → Ajouter une intégration** et choisissez **Things Mobile**.
3. Saisissez votre identifiant (avec `@` si c'est une adresse e-mail) et votre jeton.

L'intervalle de mise à jour se règle dans les options de l'intégration : 60 minutes par défaut, de 15 à 1440 minutes. Le jeton se change avec **⋮ → Reconfigurer**.

## Signaler un problème

Ouvrez un [ticket](https://github.com/Thibanani/ha-things-mobile/issues) avec le message du journal. **Ne publiez jamais votre jeton API.**

## Licence

[MIT](LICENSE)
