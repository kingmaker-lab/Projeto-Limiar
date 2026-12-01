const connection = document.querySelector('#connection');
const agents = document.querySelector('#agents');
const empty = document.querySelector('#empty');
const template = document.querySelector('#agent-card');
const historyAgent = document.querySelector('#history-agent');
const historySubmit = document.querySelector('#history-submit');
const historyStatus = document.querySelector('#history-status');
const historyResults = document.querySelector('#history-results');
const historyRows = document.querySelector('#history-rows');
let historyRequest;
let knownIds = '';

const number = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
const date = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'medium',
});
const stateLabel = { pending: 'Aguardando heartbeat', online: 'Online', offline: 'Offline' };

function usage(used, total) {
  const gibibyte = 1024 ** 3;
  return number.format(used / gibibyte) + ' / ' + number.format(total / gibibyte) + ' GiB';
}

function render(snapshot) {
  const cards = snapshot.map(({ id, status, lastSeen, sample }) => {
    const card = template.content.cloneNode(true);
    card.querySelector('h3').textContent = id;
    const state = card.querySelector('.status');
    state.dataset.state = status;
    state.textContent = stateLabel[status];
    card.querySelector('[data-field="cpu"]').textContent =
      sample ? number.format(sample.cpuPercent) + '%' : '—';
    card.querySelector('[data-field="ram"]').textContent =
      sample ? usage(sample.ramUsed, sample.ramTotal) : '—';
    card.querySelector('[data-field="disk"]').textContent =
      sample ? usage(sample.diskUsed, sample.diskTotal) : '—';
    const time = card.querySelector('time');
    if (lastSeen !== null) time.dateTime = new Date(lastSeen).toISOString();
    time.textContent = lastSeen === null ? '—' : date.format(lastSeen);
    return card;
  });
  agents.replaceChildren(...cards);
  empty.hidden = snapshot.length > 0;

  const ids = snapshot.map(({ id }) => id);
  const idList = ids.join(' ');
  if (idList !== knownIds) {
    const selected = historyAgent.value;
    historyAgent.replaceChildren(new Option('Selecione um agente', ''),
      ...ids.map(id => new Option(id, id)));
    historyAgent.value = ids.includes(selected) ? selected : '';
    historyAgent.disabled = ids.length === 0;
    historySubmit.disabled = !historyAgent.value;
    if (!historyAgent.value) clearHistory();
    knownIds = idList;
  }
}

function clearHistory() {
  historyRequest?.abort();
  historyResults.hidden = true;
  historyRows.replaceChildren();
  historyStatus.textContent = '';
}

historyAgent.addEventListener('change', () => {
  clearHistory();
  historySubmit.disabled = !historyAgent.value;
});

document.querySelector('#history-form').addEventListener('submit', async event => {
  event.preventDefault();
  const id = historyAgent.value;
  if (!id) return;
  clearHistory();
  const request = new AbortController();
  historyRequest = request;
  historyStatus.textContent = 'Consultando histórico…';
  try {
    const response = await fetch('/api/v1/agents/' + encodeURIComponent(id) + '/history', {
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(5000)]),
    });
    if (!response.ok) throw new Error('Falha ao consultar histórico');
    const samples = await response.json();
    if (request.signal.aborted) return;
    for (const sample of samples) {
      const row = historyRows.insertRow();
      for (const value of [
        date.format(sample.receivedAt),
        number.format(sample.cpuPercent) + '%',
        usage(sample.ramUsed, sample.ramTotal),
        usage(sample.diskUsed, sample.diskTotal),
      ]) {
        row.insertCell().textContent = value;
      }
    }
    historyResults.hidden = samples.length === 0;
    historyStatus.textContent = samples.length
      ? number.format(samples.length) + ' amostra(s) de ' + id + '.'
      : 'Nenhuma amostra recebida.';
  } catch {
    if (!request.signal.aborted) {
      historyStatus.textContent = 'Histórico indisponível. Tente consultar novamente.';
    }
  }
});


let retryDelay = 1000;

function connect() {
  const live = new EventSource('/api/v1/events');
  live.addEventListener('agents', ({ data }) => {
    retryDelay = 1000;
    render(JSON.parse(data));
    connection.textContent = 'Telemetria ao vivo';
  });
  live.onerror = () => {
    connection.textContent = 'Reconectando ao servidor…';
    // EventSource retries stream interruptions itself. HTTP failures can close it permanently.
    if (live.readyState === EventSource.CLOSED) {
      live.close();
      setTimeout(connect, retryDelay);
      retryDelay = Math.min(retryDelay * 2, 30_000);
    }
  };
}

connect();
