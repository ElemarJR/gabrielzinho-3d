[![Gabrielzinho em 3D: topete castanho, laterais grisalhas, óculos pretos e camiseta azul, acenando na página do projeto](docs/home.jpg)](https://elemarjr.github.io/gabrielzinho-3d/)

# Gabrielzinho em 3D

**O arquiteto furioso! Anda, fala e luta.**

O Gabrielzinho nasceu como uma [ficha de personagem](modelo/ficha.png), com frente, perfil e costas. A partir dessa imagem, o Claude criou um modelo 3D com esqueleto, expressões e 19 animações.

**[Conhecer o Gabrielzinho ↗](https://elemarjr.github.io/gabrielzinho-3d/)** · [Mexer com ele](https://elemarjr.github.io/gabrielzinho-3d/#mexa)

Ele chega em breve ao [eximia FIGHT](https://elemarjr.github.io/eximia-fight/), onde o [Elemarzinho](https://elemarjr.github.io/elemarzinho-3d/) e o [Fernandinho](https://elemarjr.github.io/fernandinho-3d/) já lutam.

## O modelo

| Arquivo | Para que serve | Tamanho |
| --- | --- | --- |
| [`gabrielzinho_leve.glb`](modelo/gabrielzinho_leve.glb) | O que a página carrega. Malha e texturas compactadas | 3,0 MB |
| [`gabrielzinho_jogo.glb`](modelo/gabrielzinho_jogo.glb) | Jogos e outros programas. 154 mil triângulos, sem compactação | 16 MB |
| [`gabrielzinho_alta.glb`](modelo/gabrielzinho_alta.glb) | Vídeo e imagem. 280 mil triângulos | 21 MB |
| [`gabrielzinho.blend`](modelo/gabrielzinho.blend) | Abrir e editar no Blender | 16 MB |

- **Esqueleto:** 54 ossos, com os nomes usados pelo Mixamo. Inclui todos os dedos e os olhos.
- **Animações do dia a dia:** `Parado`, `Acenar`, `Andar` e `Falar`.
- **Animações de ação:** `Guarda`, `Avancar`, `Recuar`, `Correr`, `Agachar`, `Saltar`, `SaltoLongo`, `Rolar`, `Defender`, `Chute`, `Rasteira`, `Voadora`, `Mergulho`, `Atordoado` e `Cair`. Todas ficam no lugar: quem desloca o personagem é o jogo.
- **Rosto:** controles com os nomes usados pelo ARKit, como `jawOpen`, `mouthSmileLeft` e `browDownRight`.

Ainda não foi testado com animações do Mixamo nem com captura de rosto pelo iPhone.

## Por dentro

A cabeça parte do [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit), uma base anatômica aberta, ajustada às medidas da ficha. Braços, calça, tênis e movimentos vêm do [Elemarzinho](https://github.com/ElemarJR/elemarzinho-3d), levados às proporções dele. Cabelo, orelhas, óculos e camiseta foram esculpidos para este projeto. As cores da ficha são projetadas em todas as peças.

| Pasta | O que tem |
| --- | --- |
| [`index.html`](index.html) e [`assets/`](assets/) | A página. O 3D fica em [`boneco.js`](assets/js/boneco.js) |
| [`modelo/`](modelo/) | A ficha e os arquivos do personagem |
| [`modelo/montagem/`](modelo/montagem/) | O código em Python que junta malhas, texturas, esqueleto e animações |

Para montar o `gabrielzinho_jogo.glb` de novo, use Python 3.13.

```sh
pip install bpy==5.3.1 numpy
cd modelo/montagem
python3 montar.py
```

Use `python3 montar.py hi` para gerar a versão em alta e o arquivo do Blender. A versão leve sai do `gabrielzinho_jogo.glb` com o [`leve.mjs`](modelo/montagem/leve.mjs), em Node. Para abri-la em three.js, use o `MeshoptDecoder`.

Os movimentos de ação vêm do [eximia FIGHT](https://github.com/ElemarJR/eximia-fight). O [`luta_conv.py`](modelo/montagem/luta_conv.py) adapta cada um ao tamanho das pernas do Gabrielzinho e grava em [`luta.json`](modelo/montagem/luta.json).

A pasta traz as malhas e as texturas já prontas. As etapas de escultura e pintura, que vieram antes, não estão aqui.

## Abrir a página no seu computador

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Depois acesse [localhost na porta 8000](http://127.0.0.1:8000/).

## O que falta

A página mostra a ficha e a [lista do que ainda não bate com ela](https://elemarjr.github.io/gabrielzinho-3d/#problemas). O detalhe está nas [issues](https://github.com/ElemarJR/gabrielzinho-3d/issues).

[Recursos e licenças](licencas/README.md)

## Sobre o projeto

Um experimento de [Elemar Jr](https://elemarjr.com/), feito com o Claude. Para levar IA à engenharia de software da sua empresa, [conheça a eximia.co](https://eximia.co/).
