// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.
// Approbation dans un vrai navigateur (T4.6). Usage : node scripts/egen/check_approvals.mjs <url> <jeton>
import { chromium } from '@playwright/test';

const [url, token] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage();
const fail = async (message) => { console.log('ÉCHEC', message); await browser.close(); process.exit(1); };
await page.goto(url);
await page.getByLabel('Access token').fill(token);
await page.getByRole('button', { name: 'Sign in' }).click();
const panel = page.getByRole('alertdialog', { name: 'Actions waiting for approval' });
await panel.waitFor({ timeout: 15000 }).catch(() => fail('demande non affichée'));
if (!(await panel.innerText()).includes('delete_everything')) await fail('outil absent');
if ((await panel.innerText()).includes('canari')) await fail('secret affiché');
console.log('OK     demande affichée, secret masqué');
await panel.getByRole('button', { name: 'Approve' }).click();
await panel.waitFor({ state: 'detached', timeout: 15000 }).catch(() => fail('décision non enregistrée'));
console.log('OK     approbation enregistrée');
await browser.close();
