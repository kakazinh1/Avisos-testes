# Gerador de Aviso de Serviço - SAMTAL

Versão para Render Free usando **modelo visual exato**.

Nesta versão o sistema não tenta converter o DOCX no servidor. O DOCX pode perder formatação quando convertido no Linux/Render por falta de fontes, diferença de renderização ou objetos do Word. Para evitar isso, o modelo foi convertido uma vez para imagem e o sistema preenche os campos por cima.

## Campos aceitos

Use a mensagem neste padrão:

```text
Condomínio: Residencial Exemplo
Data: 05/07/2026
Hora inicial: 08h
Hora final: 11h
Pragas: baratas, formigas e escorpiões
Áreas: áreas comuns, guarita, casa de lixo e garagem
```

Também aceita `Condominio` sem acento e `Areas` sem acento.

## Como subir no GitHub

Envie todos os arquivos para a raiz do repositório:

```text
app.py
Dockerfile
requirements.txt
render.yaml
README.md
assets/
templates/
static/
```

## Como configurar no Render

- New Web Service
- Conectar ao repositório do GitHub
- Environment: Docker
- Branch: main
- Root Directory: deixar vazio, caso os arquivos estejam na raiz
- Plan: Free

## Observação

Como o modelo é visual, a formatação fica estável. Se quiser alterar o design, será necessário atualizar as imagens dentro da pasta `assets`.
