const connection = document.querySelector('#connection');
const agents = document.querySelector('#agents');
const empty = document.querySelector('#empty');
const template = document.querySelector('#agent-card');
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
}

const live = new EventSource('/api/v1/events');
live.addEventListener('agents', ({ data }) => {
  render(JSON.parse(data));
  connection.textContent = 'Telemetria ao vivo';
});
live.onerror = () => {
  connection.textContent = 'Reconectando ao servidor…';
};
