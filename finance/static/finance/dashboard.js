let byCategoryChart = null;
let netLineChart = null;
let stackedBarChart = null;
// register datalabels plugin
if(window.Chart && window.Chart.register){
  try{ Chart.register(window['chartjs-plugin-datalabels']); }catch(e){ console.warn('datalabels plugin register failed', e); }
}

function palette(n){
  const base = ['#007bff','#28a745','#dc3545','#ffc107','#6f42c1','#20c997','#fd7e14','#6610f2'];
  return Array.from({length:n}).map((_,i)=>base[i%base.length]);
}

async function loadAnalytics() {
  const res = await fetch('/finance/api/analytics/');
  const data = await res.json();
  document.getElementById('balance').innerText = `Income: ${data.total_income} — Expenses: ${data.total_expense}`;

  // by-category datasets
  const expenses = data.by_category.expenses || {};
  const incomes = data.by_category.incomes || {};
  const net = data.by_category.net || {};

  const labels = Array.from(new Set([...Object.keys(expenses), ...Object.keys(incomes), ...Object.keys(net)]));
  const expVals = labels.map(l=>expenses[l]||0);
  const incVals = labels.map(l=>incomes[l]||0);
  const netVals = labels.map(l=>net[l]||0);

  const ctx = document.getElementById('byCategoryChart').getContext('2d');
  const colors = palette(labels.length);
  if(byCategoryChart) byCategoryChart.destroy();
  byCategoryChart = new Chart(ctx, {
    type: 'pie',
    data: {
      labels: labels,
      datasets: [{ data: expVals, backgroundColor: colors }]
    },
    options: {
      plugins: {
        legend: { position: 'bottom' },
        tooltip: {
          callbacks: {
            label: function(ctx){
              const val = ctx.raw || 0;
              const sum = ctx.dataset.data.reduce((a,b)=>a+(b||0),0);
              const pct = sum?((val/sum)*100).toFixed(1):'0.0';
              return `${ctx.label}: ${val} (${pct}%)`;
            }
          }
        },
        datalabels: {
          color: '#fff',
          formatter: (value, ctx)=>{
            const sum = ctx.chart.data.datasets[0].data.reduce((a,b)=>a+(b||0),0);
            const pct = sum?Math.round((value/sum)*100):0;
            return pct>0?pct+'%':'';
          }
        }
      }
    }
  });

  // set up toggle buttons with active state
  function setActiveToggle(activeId){
    ['toggle-exp','toggle-inc','toggle-net'].forEach(id=>{
      const el = document.getElementById(id);
      if(!el) return;
      if(id===activeId) el.classList.add('active'); else el.classList.remove('active');
    });
  }
  document.getElementById('toggle-exp').onclick = ()=>{ byCategoryChart.data.datasets[0].data = expVals; byCategoryChart.update(); setActiveToggle('toggle-exp'); };
  document.getElementById('toggle-inc').onclick = ()=>{ byCategoryChart.data.datasets[0].data = incVals; byCategoryChart.update(); setActiveToggle('toggle-inc'); };
  document.getElementById('toggle-net').onclick = ()=>{ byCategoryChart.data.datasets[0].data = netVals; byCategoryChart.update(); setActiveToggle('toggle-net'); };
  // default to expenses active
  setActiveToggle('toggle-exp');

  // net line chart (full 12-month series kept in closure)
  const monthsAll = data.monthly.labels || [];
  const mIncomeAll = data.monthly.income || [];
  const mExpenseAll = data.monthly.expense || [];
  const mNetAll = data.monthly.net || [];

  function sliceForRange(arr, range){
    if(range>=arr.length) return arr.slice();
    return arr.slice(arr.length-range);
  }

  function updateMonthlyCharts(rangeMonths){
    const labels = sliceForRange(monthsAll, rangeMonths);
    const inc = sliceForRange(mIncomeAll, rangeMonths);
    const exp = sliceForRange(mExpenseAll, rangeMonths);
    const net = sliceForRange(mNetAll, rangeMonths);

    // update or create line
    const ctxLine = document.getElementById('netLineChart').getContext('2d');
    if(netLineChart) {
      netLineChart.data.labels = labels; netLineChart.data.datasets[0].data = net; netLineChart.update();
    } else {
      netLineChart = new Chart(ctxLine, {
        type: 'line',
        data: { labels: labels, datasets: [{ label: 'Net', data: net, borderColor: '#007bff', backgroundColor: 'rgba(0,123,255,0.12)', fill: true }] },
        options: { scales: { x: { ticks: { maxRotation: 0 } } }, plugins: { tooltip: { callbacks: { label: (c)=>`Net: ${c.raw}` } } } }
      });
    }

    // update or create stacked bar
    const ctxBar = document.getElementById('stackedBarChart').getContext('2d');
    if(stackedBarChart){
      stackedBarChart.data.labels = labels; stackedBarChart.data.datasets[0].data = inc; stackedBarChart.data.datasets[1].data = exp; stackedBarChart.update();
    } else {
      stackedBarChart = new Chart(ctxBar, {
        type: 'bar',
        data: { labels: labels, datasets: [ { label: 'Income', data: inc, backgroundColor: '#28a745' }, { label: 'Expense', data: exp, backgroundColor: '#dc3545' } ] },
        options: { scales: { x: { stacked: true }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: (c)=>`${c.dataset.label}: ${c.raw}` } } } }
      });
    }
  }

  // initialize monthly charts for default 12 months
  updateMonthlyCharts(12);

  // range selector buttons
  document.querySelectorAll('#range-group [data-range]').forEach(btn=>{
    btn.onclick = ()=>{
      const r = parseInt(btn.getAttribute('data-range'))||12;
      document.querySelectorAll('#range-group [data-range]').forEach(b=>b.classList.remove('active'));
      btn.classList.add('active');
      updateMonthlyCharts(r);
    };
  });
}

async function loadBudgets(){
  const res = await fetch('/finance/api/budgets/');
  const data = await res.json();
  const container = document.getElementById('budgets');
  container.innerHTML = '';
  for(const b of data.budgets){
    const limit = b.limit;
    const spent = b.spent || 0;
    const pct = limit ? Math.min(100, Math.round((spent/limit)*100)) : 0;
    const div = document.createElement('div');
    div.className = 'mb-2';
    div.innerHTML = `<div class='d-flex justify-content-between'><small>${b.category}</small><small>${spent}${limit?` / ${limit}`:''}</small></div>`;
    const bar = document.createElement('div');
    bar.className = 'progress';
    const inner = document.createElement('div');
    inner.className = 'progress-bar';
    inner.setAttribute('role','progressbar');
    inner.setAttribute('aria-valuenow', String(pct));
    inner.setAttribute('aria-valuemin', '0');
    inner.setAttribute('aria-valuemax', '100');
    inner.style.width = pct + '%';
    inner.style.background = b.color || '#007bff';
    inner.textContent = pct + '%';
    bar.appendChild(inner);
    div.appendChild(bar);
    container.appendChild(div);
  }
}
loadAnalytics();
loadBudgets();
// populate budget category select
async function loadBudgetCategories(){
  const res = await fetch('/finance/api/categories/');
  const data = await res.json();
  const sel = document.getElementById('budget-category');
  sel.innerHTML = '';
  for(const c of data.categories){
    const opt = document.createElement('option'); opt.value = c.id; opt.textContent = c.name; sel.appendChild(opt);
  }
}
loadBudgetCategories();

document.getElementById('create-budget').addEventListener('click', async (e)=>{
  e.preventDefault();
  const cid = document.getElementById('budget-category').value;
  const limit = document.getElementById('budget-limit').value;
  if(!cid || !limit) return alert('Select category and provide a limit');
  const payload = new URLSearchParams(); payload.append('category_id', cid); payload.append('limit', limit);
  const csrf = (function(){return (function(n){let v=null; if(document.cookie && document.cookie!==''){const cookies=document.cookie.split(';'); for(let i=0;i<cookies.length;i++){const cookie=cookies[i].trim(); if(cookie.substring(0,n.length+1)===(n+'=')){v=decodeURIComponent(cookie.substring(n.length+1));break;}}}return v;})('csrftoken');})();
  const res = await fetch('/finance/api/add_budget/', {method:'POST', body: payload, credentials: 'same-origin', headers: {'X-CSRFToken': csrf, 'Content-Type':'application/x-www-form-urlencoded;charset=UTF-8'}});
  if(res.ok){
    const respBody = await res.json().catch(()=>null);
    console.log('create-budget response', respBody);
    await loadBudgets();
    alert('Budget saved');
  } else { const txt = await res.text().catch(()=>null); alert('Error saving budget: '+(txt||res.status)); }
});
