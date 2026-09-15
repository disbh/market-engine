const $ = id => document.getElementById(id);
let state = {orders: [], fills: []}, side = 'BUY', tab = 'orders', editing = null, pending = false;
let turnstileWidget = null, turnstileToken = '';
const num = n => n.toLocaleString('en-US');
const money = n => n == null ? '—' : n.toLocaleString('en-US', {style:'currency',currency:'USD',maximumFractionDigits:2});
const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function levels(orders, direction) {
  const grouped = new Map();
  orders.filter(o => o.side === direction).forEach(o => grouped.set(o.price, (grouped.get(o.price) || 0) + o.curr_quantity));
  let total = 0;
  return [...grouped].sort((a,b) => direction === 'BUY' ? b[0]-a[0] : a[0]-b[0]).map(([price,quantity]) => ({price,quantity,total:total+=quantity}));
}
function render() {
  const symbol = $('symbol').value.toUpperCase();
  const open = state.orders.filter(o => o.curr_quantity > 0);
  const orders = open.filter(o => o.ticker === symbol);
  const bids = levels(orders,'BUY'), asks = levels(orders,'SELL');
  $('best-bid').textContent = money(bids[0]?.price); $('best-ask').textContent = money(asks[0]?.price);
  $('spread').textContent = bids.length && asks.length ? money(asks[0].price-bids[0].price) : '—';
  $('volume').innerHTML = num(state.fills.filter(f => f.ticker === symbol).reduce((n,f)=>n+f.quantity,0))+' <small>shares</small>';
  for (const [id,list,color] of [['bids',bids,'23,114,92'],['asks',asks,'173,73,62']]) {
    const max = Math.max(1,...list.map(l=>l.quantity));
    $(id).innerHTML = list.length ? list.slice(0,8).map(l=>`<tr style="--tint:rgba(${color},.08);--depth:${l.quantity/max*100}%"><td class="${id==='bids'?'buy':'sell'}">${money(l.price)}</td><td>${num(l.quantity)}</td><td>${num(l.total)}</td></tr>`).join('') : `<tr><td class="empty" colspan="3">No ${id==='bids'?'buy':'sell'} orders yet.<br>Place an order to start the book.</td></tr>`;
  }
  $('order-count').textContent = open.length; $('fill-count').textContent = state.fills.length;
  const rows = tab === 'orders' ? [...open].reverse() : [...state.fills].reverse();
  $('activity-content').innerHTML = !rows.length ? `<div class="empty-state"><strong>${tab==='orders'?'Your order desk is clear.':'No matches yet.'}</strong>${tab==='orders'?'Open orders will appear here as you place them.':'A buy and sell order match when their prices cross.'}</div>` : tab === 'orders' ? `<table><thead><tr><th>Order</th><th>Symbol</th><th>Side</th><th>Remaining</th><th>Limit price</th><th>Status</th><th>Actions</th></tr></thead><tbody>${rows.map(o=>`<tr><td>#${o.order_id}</td><td>${escapeHTML(o.ticker)}</td><td class="${o.side==='BUY'?'buy':'sell'}">${o.side}</td><td>${num(o.curr_quantity)}</td><td>${money(o.price)}</td><td class="status">${o.curr_quantity<o.init_quantity?'Partially filled':'Open'}</td><td><button class="row-button" data-edit="${o.order_id}" aria-label="Edit order ${o.order_id}">Edit</button><button class="row-button" data-cancel="${o.order_id}" aria-label="Cancel order ${o.order_id}">Cancel</button></td></tr>`).join('')}</tbody></table>` : `<table><thead><tr><th>Match</th><th>Symbol</th><th>Quantity</th><th>Price</th><th>Value</th><th>Buy order</th><th>Sell order</th></tr></thead><tbody>${rows.map((f,i)=>`<tr><td>${state.fills.length-i}</td><td>${escapeHTML(f.ticker)}</td><td>${num(f.quantity)}</td><td>${money(f.price)}</td><td>${money(f.price*f.quantity)}</td><td>#${f.buy_order_id}</td><td>#${f.sell_order_id}</td></tr>`).join('')}</tbody></table>`;
}
function ticket() {
  $('buy').setAttribute('aria-pressed',side==='BUY'); $('sell').setAttribute('aria-pressed',side==='SELL');
  $('submit').innerHTML = `${editing ? 'Save changes' : `Place ${side.toLowerCase()} order`} <span>↗</span>`;
  $('submit').classList.toggle('sell-button',side==='SELL');
  $('estimate').textContent = +$('price').value > 0 && +$('quantity').value > 0 ? money(+$('price').value * +$('quantity').value) : '—';
  $('ticket-title').textContent = editing ? `Edit order #${editing}` : 'New order';
  $('discard').hidden = !editing;
  $('verification').hidden = !!editing;
  for (const id of ['buy','sell','ticker']) $(id).disabled = !!editing;
}
async function command(body, success) {
  if (pending) return;
  if (body.action === 'place') {
    if (!turnstileToken) {
      $('notice').style.color = 'var(--sell)';
      $('notice').textContent = 'Complete the verification before placing an order.';
      return;
    }
    body.turnstile_token = turnstileToken;
  }
  pending = true; $('submit').disabled = true; $('notice').textContent = '';
  try {
    const response = await fetch('/api/orders',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const data = await response.json(); if (!response.ok) throw new Error(data.error || 'Order could not be processed.');
    state = data; editing = null; ticket(); render(); $('notice').style.color='var(--buy)'; $('notice').textContent=success;
  } catch (error) { $('notice').style.color='var(--sell)'; $('notice').textContent=error.message; }
  finally {
    pending=false; $('submit').disabled=false;
    if (body.action === 'place') {
      turnstileToken = '';
      if (turnstileWidget !== null) window.turnstile.reset(turnstileWidget);
    }
  }
}
$('order-form').addEventListener('submit',event=>{event.preventDefault();command({action:editing?'modify':'place',id:editing,ticker:$('ticker').value.toUpperCase(),side,quantity:Number($('quantity').value),price:Number($('price').value)},editing?'Order updated.':'Order placed. Review the book and fills below.');});
for (const value of ['BUY','SELL']) $(value.toLowerCase()).onclick=()=>{side=value;ticket();};
for (const id of ['quantity','price']) $(id).oninput=ticket;
$('symbol').oninput=()=>{if(!editing)$('ticker').value=$('symbol').value.toUpperCase();render();};
$('discard').onclick=()=>{editing=null;ticket();};
function switchTab(value) {tab=value;for(const t of ['orders','fills']){ $(t+'-tab').setAttribute('aria-selected',t===tab);$(t+'-tab').tabIndex=t===tab?0:-1;}$('activity-content').setAttribute('aria-labelledby',tab+'-tab');render();}
for(const t of ['orders','fills']) {$(t+'-tab').onclick=()=>switchTab(t);$(t+'-tab').onkeydown=e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();switchTab(e.key==='Home'?'orders':e.key==='End'?'fills':tab==='orders'?'fills':'orders');$(tab+'-tab').focus();}};}
$('activity-content').onclick=event=>{
  const button=event.target.closest('button');if(!button||pending)return;
  if(button.dataset.cancel)command({action:'cancel',id:Number(button.dataset.cancel)},'Order cancelled.');
  if(button.dataset.edit){const o=state.orders.find(o=>o.order_id===Number(button.dataset.edit));editing=o.order_id;side=o.side;$('ticker').value=o.ticker;$('quantity').value=o.curr_quantity;$('price').value=o.price;ticket();$('quantity').focus();}
};
async function refresh(){if(pending)return;try{const response=await fetch('/api/state');if(!response.ok)throw Error();state=await response.json();render();$('connection').textContent='Engine connected · Session active';}catch{$('connection').textContent='Engine unavailable · Reconnecting…';}}
ticket();render();refresh();setInterval(refresh,3000);

async function setupTurnstile() {
  try {
    const response = await fetch('/api/config');
    if (!response.ok) throw new Error('Configuration unavailable');
    const config = await response.json();
    await new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.onload = resolve;
      script.onerror = reject;
      document.head.appendChild(script);
    });
    const label = config.turnstile_test_mode ? 'Test verification · No real bot protection' : 'Order verification';
    $('verification-status').textContent = label;
    turnstileWidget = window.turnstile.render('#turnstile-widget', {
      sitekey: config.turnstile_site_key,
      size: 'flexible',
      callback: token => { turnstileToken = token; $('verification-status').textContent = label; },
      'expired-callback': () => { turnstileToken = ''; $('verification-status').textContent = 'Verification expired. Please verify again.'; },
      'error-callback': () => { turnstileToken = ''; $('verification-status').textContent = 'Verification unavailable. Check your connection or reload.'; }
    });
  } catch {
    $('verification-status').textContent = 'Verification unavailable. Check your connection or reload.';
  }
}
setupTurnstile();
