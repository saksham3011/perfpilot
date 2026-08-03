// PerfPilot Web UI Client Application Logic

let latencyChart = null;
let throughputChart = null;
let requestsChart = null;
let historicalExecutions = [];

document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  fetchSystemStatus();
  fetchTestPlans();
  fetchHistory();
  fetchClusterPods();
  fetchKafkaStatus();

  document.getElementById('btn-refresh').addEventListener('click', refreshAll);
  document.getElementById('runner-form').addEventListener('submit', handleTestRun);
  
  const testWebhookBtn = document.getElementById('btn-test-webhook');
  if (testWebhookBtn) {
    testWebhookBtn.addEventListener('click', handleTestWebhook);
  }

  const historySearch = document.getElementById('history-search');
  if (historySearch) {
    historySearch.addEventListener('input', filterHistoryTable);
  }
});

// Tab Navigation
function initTabs() {
  const navBtns = document.querySelectorAll('.nav-btn');
  navBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const tabId = btn.getAttribute('data-tab');
      switchToTab(tabId);
    });
  });
}

function switchToTab(tabId) {
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));

  const activeBtn = document.querySelector(`.nav-btn[data-tab="${tabId}"]`);
  const activeTab = document.getElementById(tabId);

  if (activeBtn) activeBtn.classList.add('active');
  if (activeTab) activeTab.classList.add('active');

  // Update headers
  const titleEl = document.getElementById('current-tab-title');
  const subEl = document.getElementById('current-tab-subtitle');

  const titles = {
    'tab-dashboard': ['Executive Performance Dashboard', 'Real-time metrics, test plan execution, and latency insights'],
    'tab-runner': ['JMeter Test Execution Engine', 'Launch non-GUI performance runs and monitor live metrics'],
    'tab-analytics': ['Performance Analytics & Trends', 'Visualize P95/P99 latencies, throughput, and error rates'],
    'tab-history': ['Execution Audit History', 'Browse, filter, and open historical HTML benchmark reports'],
    'tab-settings': ['System Diagnostics & API Specs', 'Inspect local JMeter binaries, DB state, and API routes']
  };

  if (titles[tabId]) {
    titleEl.textContent = titles[tabId][0];
    subEl.textContent = titles[tabId][1];
  }

  if (tabId === 'tab-analytics') {
    renderAnalyticsCharts();
  }
}

// Fetch System Status
async function fetchSystemStatus() {
  try {
    const res = await fetch('/api/system/status');
    const data = await res.json();

    const badgeText = document.getElementById('sys-status-text');
    const jmeterPath = document.getElementById('dash-jmeter-path');
    const jmeterStatus = document.getElementById('dash-jmeter-status');
    const setPath = document.getElementById('set-jmeter-path');
    const setStatus = document.getElementById('set-jmeter-status');

    if (data.jmeter_installed) {
      if (badgeText) badgeText.textContent = 'System Ready';
      if (jmeterStatus) {
        jmeterStatus.textContent = 'Installed';
        jmeterStatus.className = 'badge badge-success';
      }
      if (setStatus) {
        setStatus.textContent = 'Verified';
        setStatus.className = 'badge badge-success';
      }
    } else {
      if (badgeText) badgeText.textContent = 'JMeter Missing';
      if (jmeterStatus) {
        jmeterStatus.textContent = 'Not Found';
        jmeterStatus.className = 'badge badge-danger';
      }
      if (setStatus) {
        setStatus.textContent = 'Not Found';
        setStatus.className = 'badge badge-danger';
      }
    }

    if (jmeterPath) jmeterPath.textContent = data.jmeter_path || 'Not Configured';
    if (setPath) setPath.textContent = data.jmeter_path || 'Not Configured';
  } catch (err) {
    console.error('Failed to fetch system status:', err);
  }
}

// Fetch Available Test Plans
async function fetchTestPlans() {
  try {
    const res = await fetch('/api/testplans');
    const data = await res.json();
    const plans = data.test_plans || [];

    const selectEl = document.getElementById('runner-select-plan');
    const dashListEl = document.getElementById('dashboard-testplans-list');

    selectEl.innerHTML = '';
    if (plans.length === 0) {
      selectEl.innerHTML = '<option value="">No .jmx plans found in testplans/</option>';
      if (dashListEl) dashListEl.innerHTML = '<div class="text-muted">No .jmx plans available. Add files to testplans/ folder.</div>';
      return;
    }

    dashListEl.innerHTML = '';
    plans.forEach((plan, index) => {
      // Option in dropdown
      const opt = document.createElement('option');
      opt.value = plan.filename;
      opt.textContent = `${plan.filename} (${plan.size_kb} KB)`;
      selectEl.appendChild(opt);

      // Card in dashboard list
      const planItem = document.createElement('div');
      planItem.className = 'health-row';
      planItem.innerHTML = `
        <div>
          <strong style="color:#fff;"><i class="fa-regular fa-file-code"></i> ${plan.filename}</strong>
          <div style="font-size:11px; color:var(--text-muted);">Size: ${plan.size_kb} KB</div>
        </div>
        <button class="btn btn-xs btn-primary" onclick="quickRunPlan('${plan.filename}')">
          <i class="fa-solid fa-play"></i> Run Plan
        </button>
      `;
      dashListEl.appendChild(planItem);
    });
  } catch (err) {
    console.error('Failed to fetch test plans:', err);
  }
}

function quickRunPlan(filename) {
  const selectEl = document.getElementById('runner-select-plan');
  if (selectEl) selectEl.value = filename;
  switchToTab('tab-runner');
}

// Fetch Execution History
async function fetchHistory() {
  try {
    const res = await fetch('/api/executions/history');
    const data = await res.json();
    historicalExecutions = data.executions || [];

    updateDashboardMetrics(historicalExecutions);
    renderRecentTable(historicalExecutions);
    renderHistoryTable(historicalExecutions);
    renderAnalyticsCharts();
  } catch (err) {
    console.error('Failed to fetch execution history:', err);
  }
}

// Update Overview Dashboard Stat Cards
function updateDashboardMetrics(executions) {
  document.getElementById('dash-total-runs').textContent = executions.length;

  if (executions.length === 0) {
    document.getElementById('dash-avg-p95').textContent = '0 ms';
    document.getElementById('dash-error-rate').textContent = '0.00 %';
    document.getElementById('dash-max-tput').textContent = '0 r/s';
    return;
  }

  let totalP95 = 0;
  let totalErrorRate = 0;
  let maxTput = 0;

  executions.forEach(ex => {
    const m = ex.metrics || {};
    totalP95 += m.p95_response_time || 0;
    totalErrorRate += m.error_rate || 0;
    if ((m.throughput || 0) > maxTput) maxTput = m.throughput;
  });

  const avgP95 = Math.round(totalP95 / executions.length);
  const avgErrorRate = (totalErrorRate / executions.length).toFixed(2);

  document.getElementById('dash-avg-p95').textContent = `${avgP95} ms`;
  document.getElementById('dash-error-rate').textContent = `${avgErrorRate} %`;
  document.getElementById('dash-max-tput').textContent = `${maxTput.toFixed(1)} r/s`;
}

// Render Recent Table on Dashboard
function renderRecentTable(executions) {
  const tableBody = document.getElementById('dash-recent-table');
  if (!tableBody) return;

  if (executions.length === 0) {
    tableBody.innerHTML = '<tr><td colspan="6" class="text-center">No past executions found. Launch a test plan to see results!</td></tr>';
    return;
  }

  const recent = executions.slice(0, 5);
  tableBody.innerHTML = '';

  recent.forEach(ex => {
    const m = ex.metrics || {};
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong style="color:#c7d2fe;">${ex.name}</strong></td>
      <td>${m.total_requests || 0}</td>
      <td><span class="badge ${m.error_rate > 0 ? 'badge-danger' : 'badge-success'}">${(m.error_rate || 0).toFixed(2)}%</span></td>
      <td>${(m.average_response_time || 0).toFixed(1)} ms</td>
      <td><strong>${m.p95_response_time || 0} ms</strong></td>
      <td>
        <a href="${ex.report_file}" target="_blank" class="btn btn-xs btn-outline">
          <i class="fa-solid fa-globe"></i> View Report
        </a>
      </td>
    `;
    tableBody.appendChild(tr);
  });
}

// Render Full History Table
function renderHistoryTable(executions) {
  const tableBody = document.getElementById('history-table-body');
  if (!tableBody) return;

  if (executions.length === 0) {
    tableBody.innerHTML = '<tr><td colspan="8" class="text-center">No execution history available.</td></tr>';
    return;
  }

  tableBody.innerHTML = '';
  executions.forEach(ex => {
    const m = ex.metrics || {};
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong style="color:#c7d2fe;">${ex.name}</strong></td>
      <td>${m.total_requests || 0}</td>
      <td><span class="badge ${m.error_rate > 0 ? 'badge-danger' : 'badge-success'}">${(m.error_rate || 0).toFixed(2)}%</span></td>
      <td>${(m.average_response_time || 0).toFixed(1)} ms</td>
      <td><strong>${m.p95_response_time || 0} ms</strong></td>
      <td>${m.p99_response_time || 0} ms</td>
      <td>${(m.throughput || 0).toFixed(1)} req/s</td>
      <td>
        <a href="${ex.report_file}" target="_blank" class="btn btn-xs btn-primary">
          <i class="fa-solid fa-chart-area"></i> HTML Report
        </a>
      </td>
    `;
    tableBody.appendChild(tr);
  });
}

// Filter History Table
function filterHistoryTable(e) {
  const query = e.target.value.toLowerCase();
  const filtered = historicalExecutions.filter(ex => ex.name.toLowerCase().includes(query));
  renderHistoryTable(filtered);
}

// Handle Test Launch
async function handleTestRun(e) {
  e.preventDefault();

  const planSelect = document.getElementById('runner-select-plan');
  const selectedPlan = planSelect.value;

  if (!selectedPlan) {
    alert('Please select a valid JMX test plan.');
    return;
  }

  const btn = document.getElementById('btn-launch-test');
  const badge = document.getElementById('runner-status-badge');
  const terminal = document.getElementById('terminal-output');
  const resCard = document.getElementById('run-result-card');

  btn.disabled = true;
  btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Executing JMeter Test...';
  badge.textContent = 'Running';
  badge.className = 'badge badge-running';

  appendTerminalLog(`[Execution Started] Target: ${selectedPlan}`);
  appendTerminalLog(`[JMeter] Launching non-GUI engine: jmeter -n -t ${selectedPlan} -l results.jtl -e -o report`);

  try {
    const res = await fetch('/api/executions/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ test_plan: selectedPlan })
    });

    const data = await res.json();

    if (res.ok) {
      appendTerminalLog(`[JMeter] Execution Completed Successfully!`);
      appendTerminalLog(`[Analyzer] Results processed. Metrics saved to summary.json & summary.csv`);

      badge.textContent = 'Success';
      badge.className = 'badge badge-success';

      // Display result box
      if (data.metrics) {
        displayRunMetrics(data.metrics, data.report_url);
        resCard.style.display = 'block';
      }

      // Refresh data
      fetchHistory();
    } else {
      appendTerminalLog(`[ERROR] Test run failed: ${data.detail || 'Unknown error'}`);
      badge.textContent = 'Failed';
      badge.className = 'badge badge-danger';
    }
  } catch (err) {
    appendTerminalLog(`[ERROR] Network or server error: ${err.message}`);
    badge.textContent = 'Error';
    badge.className = 'badge badge-danger';
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-rocket"></i> Launch Performance Test';
  }
}

function appendTerminalLog(msg) {
  const terminal = document.getElementById('terminal-output');
  if (!terminal) return;

  const timeStr = new Date().toLocaleTimeString();
  const line = document.createElement('div');
  line.className = 'term-line';
  line.innerHTML = `<span class="term-time">[${timeStr}]</span> ${msg}`;
  terminal.appendChild(line);
  terminal.scrollTop = terminal.scrollHeight;
}

function displayRunMetrics(m, reportUrl) {
  document.getElementById('res-total-req').textContent = m.total_requests || 0;
  document.getElementById('res-success-req').textContent = m.successful_requests || 0;
  document.getElementById('res-failed-req').textContent = m.failed_requests || 0;
  document.getElementById('res-error-rate').textContent = `${(m.error_rate || 0).toFixed(2)}%`;
  document.getElementById('res-avg-time').textContent = `${(m.average_response_time || 0).toFixed(1)} ms`;
  document.getElementById('res-p95-time').textContent = `${m.p95_response_time || 0} ms`;
  document.getElementById('res-p99-time').textContent = `${m.p99_response_time || 0} ms`;
  document.getElementById('res-tput').textContent = `${(m.throughput || 0).toFixed(2)} req/s`;

  const linkEl = document.getElementById('run-html-link');
  if (linkEl && reportUrl) {
    linkEl.href = reportUrl;
  }
}

// Render Analytics Charts with Chart.js
function renderAnalyticsCharts() {
  if (historicalExecutions.length === 0) return;

  // Sort executions oldest first for chronologic chart
  const sorted = [...historicalExecutions].reverse();
  const labels = sorted.map(e => e.name.replace('.jmx', '').substring(0, 24));
  const avgTimes = sorted.map(e => (e.metrics?.average_response_time || 0).toFixed(1));
  const p95Times = sorted.map(e => e.metrics?.p95_response_time || 0);
  const p99Times = sorted.map(e => e.metrics?.p99_response_time || 0);
  const tputs = sorted.map(e => (e.metrics?.throughput || 0).toFixed(1));
  const reqs = sorted.map(e => e.metrics?.total_requests || 0);
  const errs = sorted.map(e => e.metrics?.failed_requests || 0);

  // Latency Chart
  const ctxLatency = document.getElementById('chart-latency');
  if (ctxLatency) {
    if (latencyChart) latencyChart.destroy();
    latencyChart = new Chart(ctxLatency, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [
          { label: 'P95 Latency (ms)', data: p95Times, borderColor: '#a855f7', backgroundColor: 'rgba(168, 85, 247, 0.1)', tension: 0.3, fill: true },
          { label: 'P99 Latency (ms)', data: p99Times, borderColor: '#ef4444', backgroundColor: 'transparent', borderDash: [5, 5], tension: 0.3 },
          { label: 'Avg Latency (ms)', data: avgTimes, borderColor: '#3b82f6', backgroundColor: 'transparent', tension: 0.3 }
        ]
      },
      options: {
        responsive: true,
        plugins: { legend: { labels: { color: '#9ca3af' } } },
        scales: {
          x: { ticks: { color: '#6b7280' }, grid: { color: 'rgba(255,255,255,0.05)' } },
          y: { ticks: { color: '#6b7280' }, grid: { color: 'rgba(255,255,255,0.05)' } }
        }
      }
    });
  }

  // Throughput Chart
  const ctxTput = document.getElementById('chart-throughput');
  if (ctxTput) {
    if (throughputChart) throughputChart.destroy();
    throughputChart = new Chart(ctxTput, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{ label: 'Throughput (req/sec)', data: tputs, backgroundColor: '#10b981', borderRadius: 4 }]
      },
      options: {
        responsive: true,
        plugins: { legend: { labels: { color: '#9ca3af' } } },
        scales: {
          x: { ticks: { color: '#6b7280' }, grid: { color: 'rgba(255,255,255,0.05)' } },
          y: { ticks: { color: '#6b7280' }, grid: { color: 'rgba(255,255,255,0.05)' } }
        }
      }
    });
  }

  // Request Volume Chart
  const ctxReqs = document.getElementById('chart-requests');
  if (ctxReqs) {
    if (requestsChart) requestsChart.destroy();
    requestsChart = new Chart(ctxReqs, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [
          { label: 'Successful Requests', data: reqs.map((r, i) => r - errs[i]), backgroundColor: '#6366f1' },
          { label: 'Failed Requests', data: errs, backgroundColor: '#ef4444' }
        ]
      },
      options: {
        responsive: true,
        scales: {
          x: { stacked: true, ticks: { color: '#6b7280' }, grid: { color: 'rgba(255,255,255,0.05)' } },
          y: { stacked: true, ticks: { color: '#6b7280' }, grid: { color: 'rgba(255,255,255,0.05)' } }
        },
        plugins: { legend: { labels: { color: '#9ca3af' } } }
      }
    });
  }
}

function refreshAll() {
  fetchSystemStatus();
  fetchTestPlans();
  fetchHistory();
  fetchClusterPods();
  fetchKafkaStatus();
}

async function fetchClusterPods() {
  try {
    const res = await fetch('/api/cluster/pods');
    const data = await res.json();
    
    const badge = document.getElementById('dash-running-pods-badge');
    if (badge) {
      badge.textContent = `Running Pods: ${data.running_pods} / ${data.total_pods}`;
      badge.className = data.running_pods === data.total_pods ? 'badge badge-success' : 'badge badge-neutral';
    }
    
    const tbody = document.getElementById('dash-pods-table-body');
    if (!tbody) return;
    
    const pods = data.pods || [];
    if (pods.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" class="text-center">No cluster pods detected.</td></tr>';
      return;
    }

    tbody.innerHTML = '';
    pods.forEach(pod => {
      const tr = document.createElement('tr');
      const isRunning = pod.status === 'Running' || pod.ready;
      const statusBadge = `<span class="badge ${isRunning ? 'badge-success' : 'badge-danger'}">${pod.status}</span>`;
      
      tr.innerHTML = `
        <td><strong style="color:#fff;"><i class="fa-solid fa-cube"></i> ${pod.name}</strong></td>
        <td>${statusBadge}</td>
        <td><span class="code-text" style="color:#60a5fa;">${pod.cpu_spec}</span></td>
        <td><span class="code-text" style="color:#34d399;">${pod.memory_spec}</span></td>
        <td>${pod.restarts}</td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error('Failed to fetch cluster pods:', err);
  }
}

async function fetchKafkaStatus() {
  try {
    const res = await fetch('/api/kafka/status');
    const data = await res.json();

    const brokerAddr = document.getElementById('kafka-broker-addr');
    const modeEl = document.getElementById('kafka-mode');
    const brokersCnt = document.getElementById('kafka-brokers-cnt');
    const groupsCnt = document.getElementById('kafka-groups-cnt');
    const topicName = document.getElementById('kafka-topic-name');

    if (brokerAddr) brokerAddr.textContent = data.broker_address;
    if (modeEl) modeEl.textContent = data.cluster_mode;
    if (brokersCnt) brokersCnt.textContent = `${data.active_brokers_count} Broker Online`;
    if (groupsCnt) groupsCnt.textContent = `${data.consumer_groups_count} Active Group`;
    if (topicName) topicName.textContent = data.topic;

    const tbody = document.getElementById('kafka-groups-table-body');
    if (!tbody) return;

    const groups = data.consumer_groups || [];
    if (groups.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-center">No active Kafka consumer groups detected.</td></tr>';
      return;
    }

    tbody.innerHTML = '';
    groups.forEach(g => {
      const tr = document.createElement('tr');
      const isZeroLag = g.consumer_lag === 0;
      const lagBadge = `<span class="badge ${isZeroLag ? 'badge-success' : 'badge-danger'}">${g.status}</span>`;

      tr.innerHTML = `
        <td><strong style="color:#c7d2fe;">${g.group_id}</strong></td>
        <td><span class="code-text">${g.topic}</span></td>
        <td><strong>${g.log_end_offset}</strong></td>
        <td>${g.current_offset}</td>
        <td><strong style="color:${isZeroLag ? '#10b981' : '#ef4444'};">${g.consumer_lag}</strong></td>
        <td>${lagBadge}</td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error('Failed to fetch Kafka status:', err);
  }
}

async function handleTestWebhook() {
  const urlInput = document.getElementById('webhook-target-url');
  const resultDiv = document.getElementById('webhook-test-result');
  const targetUrl = urlInput ? urlInput.value.trim() : '';

  if (!targetUrl) {
    alert('Please enter a target Webhook URL (e.g. https://webhook.site/your-id or Slack Webhook URL).');
    return;
  }

  resultDiv.innerHTML = '<span style="color:var(--text-muted);"><i class="fa-solid fa-spinner fa-spin"></i> Sending test payload...</span>';

  try {
    const res = await fetch('/api/webhook/test-notification', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ webhook_url: targetUrl })
    });
    const data = await res.json();

    if (res.ok) {
      resultDiv.innerHTML = `<span style="color:var(--accent-green);"><i class="fa-solid fa-check-circle"></i> Success: ${data.message}</span>`;
    } else {
      resultDiv.innerHTML = `<span style="color:var(--accent-red);"><i class="fa-solid fa-triangle-exclamation"></i> Error: ${data.detail || 'Failed to deliver webhook'}</span>`;
    }
  } catch (err) {
    resultDiv.innerHTML = `<span style="color:var(--accent-red);"><i class="fa-solid fa-triangle-exclamation"></i> Network Error: ${err.message}</span>`;
  }
}
