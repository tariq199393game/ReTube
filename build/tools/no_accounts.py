"""Turns the app into a version without accounts: no sign-in screen, no subscription check, no account items in the menu.
usage: python3 tools/no_accounts.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90])
    s = s.replace(a, b)

# one switch; with it on, the device holds its own never-expiring pass
rep("function showGate(msg){", """/* ---------- no accounts: the app opens straight away, nothing to sign in to ---------- */
var NO_ACCOUNTS = true;
function localPass(){
  const s = store.get('sub', null);
  if (!s || !s.local) store.set('sub', {id: 'local', pw: '', start: new Date().toISOString().slice(0, 10), end: '9999-12-31', max: 10, admin: false, checked: Date.now(), local: 1});
  const g = document.getElementById('gate'); if (g) g.hidden = true;
  return store.get('sub', null);
}
function showGate(msg){
  if (NO_ACCOUNTS){ localPass(); return; }""")
rep("""async function subCheck(force){
  const sub = store.get('sub', null);""", """async function subCheck(force){
  if (NO_ACCOUNTS){ localPass(); return; }
  const sub = store.get('sub', null);""")
rep("""function logout(msg, keep){ if (!keep) store.set('sub', null);""", """function logout(msg, keep){ if (NO_ACCOUNTS) return; if (!keep) store.set('sub', null);""")
rep("""function subBoot(){
  markProfile();
  const sub = store.get('sub', null);""", """function subBoot(){
  markProfile();
  if (NO_ACCOUNTS) localPass();
  const sub = store.get('sub', null);""")
open(p, 'w', encoding='utf-8').write(s)
print('ok')

# the menu: nothing about accounts (email, subscription badge, "my account", sign out)
s = open(p, encoding='utf-8').read()
rep("""<small dir="ltr">${esc(store.get('subEmail', ''))}</small>
        <span class="am-badge""", """${NO_ACCOUNTS ? '' : `<small dir="ltr">${esc(store.get('subEmail', ''))}</small>`}
        <span${NO_ACCOUNTS ? ' hidden' : ''} class="am-badge""")
rep("""      ${row('acct', 'حسابي',""", """      ${NO_ACCOUNTS ? '' : row('acct', 'حسابي',""")
rep("""<span class="am-chev">${amIcon('chev')}</span>`)}
    </div>
    <button class="am-out" data-am="out">${amIcon('out')}<span>تسجيل الخروج</span></button>`;""",
    """<span class="am-chev">${amIcon('chev')}</span>`)}
    </div>
    ${NO_ACCOUNTS ? '' : `<button class="am-out" data-am="out">${amIcon('out')}<span>تسجيل الخروج</span></button>`}`;""")
open(p, 'w', encoding='utf-8').write(s)
print('menu ok')
