const mensagem = document.getElementById('mensagem');
const btnGerar = document.getElementById('btnGerar');
const btnLimpar = document.getElementById('btnLimpar');
const statusBox = document.getElementById('status');

function setStatus(tipo, texto) {
  statusBox.className = 'status ' + tipo;
  statusBox.textContent = texto;
}

function nomeArquivoDoHeader(disposition) {
  if (!disposition) return 'aviso_de_servico.pdf';
  const match = disposition.match(/filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i);
  const name = decodeURIComponent(match?.[1] || match?.[2] || 'aviso_de_servico.pdf');
  return name;
}

btnGerar.addEventListener('click', async () => {
  btnGerar.disabled = true;
  setStatus('info', 'Gerando PDF, aguarde...');

  try {
    const resp = await fetch('/gerar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mensagem: mensagem.value })
    });

    if (!resp.ok) {
      const data = await resp.json().catch(() => ({}));
      throw new Error(data.erro || 'Não foi possível gerar o PDF.');
    }

    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = nomeArquivoDoHeader(resp.headers.get('Content-Disposition'));
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);

    setStatus('ok', 'PDF gerado com sucesso. O download foi iniciado.');
  } catch (err) {
    setStatus('erro', err.message || 'Erro ao gerar PDF.');
  } finally {
    btnGerar.disabled = false;
  }
});

btnLimpar.addEventListener('click', () => {
  mensagem.value = '';
  statusBox.style.display = 'none';
});
