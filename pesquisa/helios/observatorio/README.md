# Hélios 2027

[Portal](https://helios-limiar.vercel.app/) · [Acervo](https://helios-limiar.vercel.app/acervo/) · [EXP-001](https://helios-limiar.vercel.app/exp-001/)

Oito órbitas selecionáveis levam às simulações das frentes do Projeto Limiar. Os controles guardam os valores enquanto o visitante muda de frente. O painel apresenta os resultados consolidados de 22/12/2026, com origem na [auditoria dos blocos](../exp-001/replica/audit.txt). Os exemplos dos simuladores são independentes dessas medições.

## Rodar o observatório localmente

Use Node.js 24 ou superior. Nesta pasta, execute os comandos abaixo.

```sh
npm install
npm test
npm run build
python3 -m http.server 4173 --bind 127.0.0.1 --directory dist
```

Abra [o observatório local](http://127.0.0.1:4173/). O comando de compilação usa `node overlay.cjs --standalone`. Esse modo gera a página, as texturas, as oito simulações e o painel apenas com os arquivos desta pasta. Os links para o acervo e o relatório abrem as versões públicas online.

## Publicar o portal com o acervo local

A implantação completa também usa os arquivos legados do projeto Vercel `helios-limiar`. A implantação `dpl_BN8b943vGC7bJswJrp3xog7mvFcG` contém essa base. Preserve `build.cjs`, `publish.cjs`, `experiment.jsx`, `main.jsx`, `style.css`, `sun.jpg`, `data.json`, `verify.cjs` e o `package.json` dessa raiz.

1. Copie `atlas.jsx`, `atlas.css`, `visual.jsx`, `orbits.js`, `star.js`, `solar.cjs` e `overlay.cjs` para a raiz do projeto Vercel.
2. Execute `npm install` e `node overlay.cjs` sem opções. Publique o diretório `dist`.
3. Verifique a página inicial, o acervo em `/acervo/` e o relatório em `/exp-001/`.

## Animação e custo

- `solar.cjs` gera a textura esférica, a coroa transparente, o disco estático e o céu durante a compilação. A biblioteca 3D entra em um arquivo separado e o disco é exibido mesmo sem WebGL.
- `visual.jsx` controla visibilidade e pausa. Reduz a resolução e a quantidade de partículas em dispositivos com poucos núcleos ou pouca memória. A opção de pausa fica gravada no navegador.
- `orbits.js` calcula as geometrias sob demanda e reutiliza as posições. Cada troca começa na forma que estava visível, inclusive quando a animação é interrompida.
- `node verify-projection.cjs` testa a continuidade das transições, o enquadramento em diferentes ângulos e a presença de valores finitos. O teste cronometra 640 projeções por perfil. Os tempos representam a matemática da projeção, sem pintura, composição da página ou GPU.
