// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.
// Connexion dans un vrai navigateur (T4.3). Usage : node scripts/egen/check_login.mjs <url> <jeton> <fichier-de-révocation>
import { chromium } from '@playwright/test';
import { execSync } from 'node:child_process';

const [url, token, revoke] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage();
const statuses = [];
page.on('response', (r) => r.url().includes('/api/') && statuses.push([new URL(r.url()).pathname, r.status()]));
const fail = async (message) => { console.log('ÉCHEC', message, JSON.stringify(statuses.slice(-8))); await browser.close(); process.exit(1); };
const ok = (message) => console.log('OK     ' + message);

await page.goto(url);
await page.getByLabel('Access token').waitFor().catch(() => fail('pas d\'écran de connexion'));
if (statuses.some(([path, s]) => path !== '/api/auth/session' && s === 200)) await fail('API lue avant connexion');
ok('écran de connexion, aucune donnée avant');
await page.getByLabel('Access token').fill('egen_faux');
await page.getByRole('button', { name: 'Sign in' }).click();
await page.getByText('This token was refused.').waitFor().catch(() => fail('mauvais jeton non refusé'));
ok('mauvais jeton refusé');
statuses.length = 0;
await page.getByLabel('Access token').fill(token);
await page.getByRole('button', { name: 'Sign in' }).click();
await page.getByLabel('Access token').waitFor({ state: 'detached' }).catch(() => fail('connexion impossible'));
await page.waitForTimeout(4000);
const data = statuses.filter(([path]) => path !== '/api/auth/session');
if (!data.some(([, s]) => s === 200) || data.some(([, s]) => s === 401)) await fail('appels de l\'application');
ok(`application chargée : ${data.length} appels authentifiés`);
const leak = await page.evaluate((t) => JSON.stringify([localStorage, sessionStorage, document.cookie]).includes(t), token);
if (leak) await fail('jeton accessible au script de la page');
ok('jeton inaccessible au script de la page');
execSync(revoke);
await page.reload();
await page.getByLabel('Access token').waitFor().catch(() => fail('jeton révoqué toujours accepté'));
ok('jeton révoqué : retour à la connexion');
await browser.close();
