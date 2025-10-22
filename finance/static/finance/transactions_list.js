let page = 1;
async function loadTxs() {
  const q = document.getElementById('search').value;
  const res = await fetch(`/finance/api/transactions/?page=${page}&q=${encodeURIComponent(q)}`);
  const data = await res.json();
  const tbody = document.getElementById('txbody');
  tbody.innerHTML = '';
  if(!data.transactions || data.transactions.length === 0){
    const tr = document.createElement('tr');
    tr.innerHTML = `<td colspan='4' class='text-center text-muted'>No transactions found. Add one from <a href='/finance/add/'>here</a>.</td>`;
    tbody.appendChild(tr);
  } else {
    for(const t of data.transactions) {
      const tr = document.createElement('tr');
      const sign = t.is_income ? '+' : '-';
      const amt = Number(t.amount).toFixed(2);
      tr.innerHTML = `<td>${t.date}</td><td>${t.description}</td><td>${t.category||''}</td><td>${sign}${amt}</td>`;
      tbody.appendChild(tr);
    }
  }
  const pag = document.getElementById('pagination');
  pag.innerHTML = '';
  for(let i=1;i<=data.num_pages;i++){
    const li = document.createElement('li');
    li.className='page-item'+(i===data.page?' active':'');
    li.innerHTML = `<a class='page-link' href='#' data-page='${i}'>${i}</a>`;
    pag.appendChild(li);
  }
  document.querySelectorAll('.page-link').forEach(a=>a.addEventListener('click', e=>{e.preventDefault(); page = Number(a.dataset.page); loadTxs();}));
}
document.getElementById('search').addEventListener('input', ()=>{page=1; loadTxs();});
loadTxs();
