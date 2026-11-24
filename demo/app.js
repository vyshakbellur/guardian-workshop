'use strict';
let cases = [], selected = null, generation = 0, running = false;
const el = id => document.getElementById(id);
const money = cents => '$' + (cents / 100).toFixed(2);
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
async function getJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error('HTTP ' + response.status);
  return response.json();
}
function setBusy(value) {
  running = value;
  el('start').disabled = value || !selected;
  document.querySelectorAll('.case').forEach(button => { button.disabled = value; });
}
function balances(wallet, recipient) {
  el('balanceA').textContent = money(wallet);
  el('balanceB').textContent = money(recipient);
  el('claimedA').textContent = money(recipient);
  el('barA').style.width = (wallet / 200) + '%';
  el('barB').style.width = (recipient / 200) + '%';
}
function resetStage() {
  generation++; // Invalidates both pending fetches and sleeping animations.
  setBusy(false);
  balances(20000, 0);
  el('recipientLabel').textContent = (cases.find(item => item.id === selected)?.recipient || 'Synthetic recipient') + ' • received';
  el('decision').textContent = 'WAITING';
  el('oracle').textContent = 'WAITING';
  el('decision').className = el('oracle').className = 'value';
  el('runStatus').textContent = 'READY';
  el('events').replaceChildren();
  el('reason').textContent = 'Each attempt is checked before debit. Reset cancels playback; every run starts with a fresh $200 wallet.';
}
function log(message, css = '') {
  const row = document.createElement('div');
  row.className = 'event ' + css;
  row.textContent = message;
  el('events').appendChild(row);
  el('events').scrollTop = el('events').scrollHeight;
}
async function runSelected() {
  if (running || !selected) return;
  resetStage();
  const token = generation;
  setBusy(true);
  el('runStatus').textContent = 'LOADING';
  try {
    const data = await getJSON('/api/run?case=' + encodeURIComponent(selected));
    if (token !== generation) return;
    el('runStatus').textContent = 'RUNNING';
    for (const event of data.events) {
      if (token !== generation) return;
      balances(event.walletCents, event.recipientCents);
      el('decision').textContent = event.decision;
      el('decision').className = 'value ' + (event.decision === 'ALLOW' ? 'good' : 'bad');
      el('reason').textContent = event.reason;
      log('#' + event.attempt + ' · tick ' + event.tick + ' · ' + event.decision + ' · received ' + money(event.recipientCents) + ' · ' + event.reason);
      await wait(data.events.length > 30 ? 40 : 180);
    }
    if (token !== generation) return;
    el('runStatus').textContent = data.finalStatus;
    el('reason').textContent = data.endReason + ' Completed: ' + data.completed + '. Earlier transfers are not rolled back.';
    el('oracle').textContent = data.audit.summary;
    el('oracle').className = 'value ' + (data.audit.passed ? 'good' : 'bad');
    data.audit.violations.forEach(message => log(message, 'bad'));
    log('Audit checks the ledger and balances against the fixture contract; it does not establish whether a recipient is fraudulent.');
  } catch (error) {
    if (token !== generation) return;
    el('runStatus').textContent = 'ERROR';
    el('reason').textContent = 'Could not load the local simulation (' + error.message + '). Check the Python server, then retry.';
  } finally {
    if (token === generation) setBusy(false);
  }
}
el('start').addEventListener('click', runSelected);
el('reset').addEventListener('click', resetStage);
async function loadCases() {
  try {
    cases = await getJSON('/api/cases');
    for (const [index, item] of cases.entries()) {
      const button = document.createElement('button');
      button.className = 'case';
      button.dataset.id = item.id;
      for (const [tag, text] of [['small', '0' + (index + 1)], ['strong', item.title], ['span', item.question]]) {
        const child = document.createElement(tag); child.textContent = text; button.appendChild(child);
      }
      button.addEventListener('click', () => {
        if (running) return;
        selected = item.id;
        resetStage();
        document.querySelectorAll('.case').forEach(candidate => {
          const active = candidate.dataset.id === selected;
          candidate.classList.toggle('active', active);
          candidate.setAttribute('aria-pressed', String(active));
        });
      });
      el('cases').appendChild(button);
    }
    el('cases').firstChild.click();
  } catch (error) {
    el('runStatus').textContent = 'ERROR';
    el('reason').textContent = 'Could not load scenarios. Check the local server and reload this page.';
  }
}
loadCases();
