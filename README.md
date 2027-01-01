# Gridform 0.6.5

Editor desktop de blocos em 3D para planejar mapas FPS em studs. A interface pode ser usada em português, espanhol ou inglês.

## Mapas grandes

As vistas 2D reaproveitam camadas estáticas durante a edição. A renderização 3D atualiza apenas as faixas alteradas quando a organização das malhas permite. Em lotes grandes de polígonos, o editor descarta trechos inteiros fora do campo de visão. Essas otimizações são automáticas e preservam a geometria na exportação.

Para atualizar a partir de 0.6.1 a 0.6.4, feche o editor, faça uma cópia do projeto e extraia o pacote de atualização ao lado de main.py, substituindo os arquivos correspondentes. Inicie pelo run.bat. Para atualizar um executável local, feche o editor e execute gerar_exe.bat novamente.

## Windows 10 ou 11, 64 bits

1. Instale **Python 3.13 ou 3.12 x64** com pip e o Python Launcher ou a opção de adicionar o Python ao PATH. Se já tiver essa versão, pule a instalação.
2. Extraia o ZIP inteiro para uma pasta gravável, como Documentos. Mantenha a pasta wheels junto do run.bat.
3. Abra run.bat. Na primeira execução ele cria .venv e instala os pacotes locais. Aguarde a janela aparecer. Nas próximas execuções, use o mesmo arquivo.
4. Use File > Open e escolha examples/Foundry.gridform. Use Save As para trabalhar numa cópia.

A placa de vídeo precisa de um driver com OpenGL 3.3. O pacote contém PySide6 Essentials e Shiboken 6.8.3, NumPy 2.2.6, Manifold3D 4.0.0, assimp_py 1.2.0, ModernGL 5.12.0 e glcontext 3.3.0 para CPython 3.13 ou 3.12 x64 no Windows. A instalação dos pacotes funciona offline. Blender, Roblox Studio, compiladores e PyInstaller são dispensáveis nesta fase.

## Grupos de peças

No modo Selecionar (1), use Ctrl+clique para selecionar duas ou mais peças. Pressione **Ctrl+G** ou use **Objeto > Agrupar**. Clique em qualquer peça para selecionar o grupo inteiro, inclusive as peças ocultas. Os grupos aparecem na hierarquia e podem ser recolhidos pela seta.

- **Alt+clique** seleciona só a peça apontada e mantém o grupo. Um clique normal nela volta a selecionar o conjunto.
- **Ctrl+Alt+clique** adiciona ou remove uma peça da seleção atual.
- **Ctrl+Shift+G** desfaz o grupo da seleção. **Ctrl+Z** desfaz a última edição.
- **Ctrl+D** duplica o grupo de forma independente. Duplicar uma peça isolada cria uma cópia avulsa.
- A rotação do conjunto usa um pivô comum. Não há grupos aninhados. Agrupar conjuntos cria um único grupo com as peças selecionadas.

Mapas com grupos usam o formato 4 e precisam da versão 0.6.1 ou posterior. Mapas sem grupos continuam no formato 3. O agrupamento é uma ferramenta do editor e preserva as malhas individuais na exportação.

## Testar o mapa

1. Selecione um piso para nascer sobre ele ou limpe a seleção e aponte o centro da câmera 3D para o chão. Clique em **Play / Jogar** ou aperte **F5**.
2. Escolha o manequim de seis partes **Roblox · R6** ou **Rig personalizada**. Para a personalizada, abra um OBJ, FBX, glTF, GLB, PLY, STL ou DAE. Ajuste a altura em studs, o eixo vertical e a rotação se necessário.
3. Escolha **Primeira pessoa**, **Terceira pessoa** ou **Câmera livre**. Na livre, segure o botão direito para orbitar o personagem e gire a roda para aproximar ou afastar. Nos outros dois modos o mouse gira a câmera diretamente.

| Tecla | Função |
|---|---|
| WASD / Espaço | Andar / pular |
| 1 / 2 / 3 | Primeira pessoa / terceira pessoa / livre |
| R | Voltar ao início |
| Tab | Pausar e liberar o cursor ou continuar |
| Esc | Fechar o teste e voltar ao editor |

Esta simulação local usa uma rig estática, altura padrão de 5 studs e colisão simplificada do corpo com superfícies visíveis. Braços, acessórios e a silhueta da rig personalizada podem atravessar objetos. Confira dimensões e física finais no Roblox Studio. Em uma cena vazia a grade funciona como chão. O personagem e a câmera do teste são temporários.

## Imagem de referência

Use **Exibir > Abrir referência…** (Ctrl+Shift+I). A referência abre em uma janela independente que fica por cima dos outros aplicativos, mesmo ao minimizar o editor. Arraste a janela pelo título. Ela fecha junto com o Gridform. A roda ajusta o zoom, o botão esquerdo arrasta a imagem e dois cliques ajustam à janela. Se fechar, reabra em **Janela > Imagem de referência**. A referência fica disponível durante a sessão e não entra no mapa nem nas exportações.

## Cores e texturas

Abra **examples/Surfaces.gridform** para testar. Selecione um ou mais objetos e use o inspetor. Dá para digitar RGB de 0 a 255, colar um código HEX ou abrir o seletor de cor.

1. Clique em **Adicionar textura…** abaixo da cor. Escolha uma miniatura e clique em Aplicar ou dê dois cliques. Use × para retirar a imagem.
2. **Adicionar imagens…** copia os arquivos para a pasta **textures** junto do run.bat. Também dá para colocar PNG, JPG, BMP e outros formatos aceitos pelo Qt nessa pasta e nas subpastas. A galeria acompanha mudanças. Use Atualizar se precisar.
3. **Repetir** mantém a proporção. A altura padrão é 4 studs. Reduza o valor para repetir mais vezes ou aumente para ampliar a estampa. Prefira imagens com bordas que se encaixam. **Esticar** ajusta uma cópia aos limites do objeto em cada projeção. Em superfícies inclinadas ou curvas, o editor combina projeções locais e pode suavizar detalhes.
4. **Tingir com RGB** multiplica as cores da imagem pela cor do objeto. Áreas transparentes mostram a cor de fundo. A textura vale para o objeto inteiro e aparece na câmera 3D. As exportações mantêm a geometria e as cores base, sem levar as imagens.

O mapa guarda caminhos relativos. Ao compartilhar, leve também as imagens em uma pasta textures junto do arquivo .gridform, mantendo as subpastas. Essa pasta tem prioridade sobre a biblioteca do editor. Se uma imagem faltar, a cor continua visível. O editor abre os mapas das versões anteriores. Salve uma cópia se precisar voltar a usar o editor antigo.

## Idioma e preferências

Use Edit > Preferences… (Ctrl+,), escolha Português (Brasil), Español ou English e confirme. A alteração é imediata. O idioma fica salvo ao reiniciar. Nomes dos objetos da cena, histórico do console e nomes de arquivos mantêm o texto original. Algumas mensagens técnicas de bibliotecas externas podem aparecer em inglês.

### Unidade de comprimento

Em Editar > Preferências (Ctrl+,), selecione studs do Roblox, metros, centímetros, milímetros, pés, polegadas ou unidades Hammer. A unidade persiste neste computador. O Gridform usa 1 stud = 28 cm, seguindo https://create.roblox.com/docs/physics/units. Para Hammer, o preset adotado aqui é 16 HU = 1 pé. Nesse preset, 1 HU equivale a 1,905 cm.

O inspetor, a posição do cursor, as dimensões, a altura, a base, a velocidade de voo e os campos de distância de extrusão, chanfro e espessura usam a unidade escolhida. Por exemplo, uma parede de 10 studs aparece como 2,8 m ou 280 cm. A troca mantém o espaçamento físico da grade. Para desenhar em incrementos de 50 cm, selecione 0,5 m na grade depois de escolher metros. Em versões anteriores à 0.4.1, os passos adicionais da grade podem impedir a abertura de um projeto. Para retrocompatibilidade, escolha um passo original como 1 stud antes de salvar uma cópia.

A mudança não altera a geometria, o histórico nem a escala de importação e exportação. O projeto continua em studs. Para o Studio, mantenha a exportação glTF com fator 1. As rotações continuam em graus e a inserção de face usa porcentagem.

## Importar modelos para o Gridform

1. Use Arquivo > Importar… ou Ctrl+I. Selecione um OBJ, FBX, glTF, GLB, PLY, STL ou DAE. Para testar, experimente examples/import/example.obj ou examples/Foundry.gltf.
2. Mantenha o MTL junto do OBJ e preserve os caminhos dos buffers .bin de um glTF externo. Prefira um GLB quando quiser transportar tudo em um arquivo.
3. Compare a vista frontal com o R6 de 5 studs. Se o modelo estiver deitado, selecione a conversão de Z vertical em Y vertical. Confira as medidas da cena em X, Y e Z.
4. Mantenha as coordenadas do arquivo ou centralize o conjunto na grade, com o ponto mais baixo na altura Base Y. A posição relativa entre as peças é preservada.
5. Confirme. O editor seleciona e enquadra as malhas na cena atual. Ctrl+Z remove a importação inteira. Salve o projeto .gridform para manter a geometria editável sem depender do modelo original.

### Escala de importação

- Se houver um único R6 em pé com cabeça, tronco, braços e pernas em malhas separadas com nomes padrão em inglês, o editor sugere ajustar a altura dele para 5 studs. A escala vale para o mapa inteiro.
- Sem um R6 identificado, o editor sugere metros para glTF/GLB externos e studs para os demais arquivos, incluindo glTF do Gridform. Confira a sugestão. Em arquivos sem referência de tamanho, a escala desejada pode variar.
- Em **Mapa · usar uma medida conhecida**, selecione uma peça, como uma porta, escolha altura e digite, por exemplo, 8 studs. A prévia compara a peça ao R6. Os números da cena inteira incluem todo o mapa. Em uma malha única, use uma dimensão conhecida do conjunto.
- **Modelo · altura de 5 studs (R6)** ajusta a altura do conjunto inteiro. Use para personagens. Há também opções de metros, centímetros, studs e escala manual.

A importação lê malhas trianguladas estáticas, transformações, nomes e cores básicas quando disponíveis. Não mantém a hierarquia original, texturas, UVs, rig, animações, luzes ou câmeras. As UVs são recalculadas ao exportar. Geometria duplicada em costuras é unida por posição dentro de cada malha. Para mapas densos, prefira importar por setores. A leitura usa outro processo, mas a exibição de muitas arestas pode reduzir o desempenho. Projetos com cores personalizadas importadas devem ser abertos na versão 0.4 ou posterior. Guarde uma cópia antes de atualizar.

## Importar no Roblox Studio

Para conferir as cores, importe **examples/TestRGB.gltf**. Ele contém cinco cubos em vermelho, verde, azul, amarelo e roxo.

Em **Arquivo > Exportar glTF** (Ctrl+Alt+E), escolha **Roblox · paleta RGB embutida**. Cada peça usa a sua cor RGB numa imagem PNG compartilhada dentro do glTF. Mantenha a importação de texturas habilitada. A cor visual vem da textura e a propriedade Color da MeshPart pode permanecer branca. As imagens personalizadas da pasta textures continuam exclusivas do editor.

Para manter as coordenadas UV de projeção e a cor diretamente no material, escolha **Padrão · cores do material**. Use essa opção se for editar os materiais em outro programa.
 Teste examples/TestCube.gltf para conferir a escala. O cubo tem 4 unidades em cada eixo.

Reabra o projeto .gridform e gere um arquivo novo. A atualização não altera exportações antigas. Em File > Export glTF… (Ctrl+Alt+E) o editor gera um único .gltf com dados embutidos, sem precisar de um arquivo .bin ao lado. Use File > Import no Studio. Confira a escala na prévia, o tamanho do cubo, os materiais e as colisões. O formato glTF define unidades métricas e leitores podem aplicar conversões. Use o fator de escala se necessário. Para manter os objetos separados, deixe Merge Meshes desligado.

O leitor de modelos agora reconhece as cores dos FBX novos. O FBX da versão anterior falhou no Studio e ainda falta validar esta revisão nele.

## Exportação FBX

Em Exportador FBX, Gridform usa o gravador interno. Blender (opcional) grava o arquivo final com uma instalação local do Blender. Escolha o blender.exe instalado quando solicitado. O editor lembra o caminho e usa uma cena temporária. Testado com Blender 4.3.2 no Linux. Não é preciso ter Blender para importar modelos, editar mapas ou exportar em glTF.

Abra seu .gridform em File > Open. Use File > Export FBX… (Ctrl+Shift+E). Escolha All visible para o mapa inteiro visível ou Selection only para exportar só os objetos visíveis selecionados. Em Folder, cole o caminho completo de uma pasta existente ou clique em Browse… e escolha uma pasta. O destino inicial é Downloads, ou a pasta pessoal se Downloads não existir. Depois de exportar, o editor lembra a pasta. Digite o nome em File name, confira Save to e clique em Export FBX. O editor verifica o cabeçalho e o tamanho do arquivo e mostra o caminho. Use Open folder para abrir o diretório ou Copy path para copiar o caminho completo. File > Last FBX export… procura o último FBX registrado que ainda existe, inclusive nos logs da versão 0.3.1. A exportação não salva as alterações no projeto original. Guarde também o .gridform para continuar editando.

Para Roblox Studio, comece com fator 1.0. Em File > Import, selecione o FBX, confira Scale Unit = Studs e deixe Merge Meshes desligado para peças separadas. Confira a prévia e as dimensões antes de confirmar. Verifique Anchored e as colisões das peças estáticas no Studio. Guia oficial em https://create.roblox.com/docs/studio/importer

O exportador gera FBX binário 7.4 com Y para cima, uma malha triangulada por objeto, pivô no centro do objeto, normais de face, UVs por projeção e materiais de cor básica. As rotações são aplicadas nos vértices. O fator multiplica as posições e dimensões. Não exporta imagens, colisões personalizadas, animações nem entidades Roblox. A importação de materiais pode variar entre programas. Por convenção do arquivo, uma unidade numérica é um centímetro em leitores métricos. Para 1 unidade do Gridform corresponder a 1 metro no Blender, exporte com fator 100.

O pacote inclui os dois exemplos em FBX. O exportador roda sem Blender e sem SDK externo. Os testes no Blender 4.3.2 confirmaram geometria, posições, materiais e canais UV de ambos os exemplos. Importação no Studio e execução nativa no Windows ainda precisam ser verificadas.

## Modelagem na versão 0.3

As 12 novas formas são pirâmide, telhado de duas águas, trapézio, batente de porta, parede em L, parede curva, bloco arredondado, meio cilindro, cúpula, tubo, toro e coluna.

Escolha Shape na barra superior. B permite desenhar outra peça do tipo atual. Ajuste Segments antes de criar cilindros, cones, esferas, arcos e escadas. Nas escadas, o campo controla o número de degraus. Prism é triangular. Plane cria uma superfície aberta no plano da vista. As formas são convertidas em geometria editável na criação.

| Tecla ou comando | Como usar |
| --- | --- |
| V | Selecione a peça e clique num vértice. Ctrl+clique adiciona outros. Arraste um eixo na câmera ou arraste um marcador nas vistas 2D. |
| 2 | Selecione o quadrado azul no meio da aresta. Arraste para mover os dois extremos. |
| 3 | Clique diretamente na superfície na câmera. Nas vistas 2D, use o marcador central da face. |
| Tab | Alterne entre vértices, arestas e faces. |
| W / E / R | Com um componente selecionado, mova, gire ou redimensione arrastando um eixo na câmera. Pressione 1 para voltar ao objeto. |
| Ctrl+T | Digite o ângulo em graus. Selecione X, Y, Z ou a normal da face. |
| Ctrl+E | Extrude avança a face selecionada pela normal, em studs. Também dá volume a um Plane. |
| I | Inset cria uma face interna. O percentual controla a redução em direção ao centro. |
| Ctrl+B | Bevel corta a aresta selecionada. No modo de objeto, corta todas as arestas externas. |
| Ctrl+H | Hollow cria uma cavidade interna fechada. Para ver o interior, faça uma abertura com Carve ou corte a peça. |
| C | Selecione o sólido, pressione C e arraste uma linha atravessando a peça numa vista 2D. As duas metades ficam selecionadas. |
| Geometry > Carve | Selecione a parede e os cortadores. A peça que aparece primeiro na hierarquia é a base. As demais são subtraídas e consumidas. |
| Geometry > Union ou Intersection | Combina os sólidos selecionados ou mantém o volume comum. Ctrl+Z desfaz a operação inteira. |

**Girar uma face.** Pressione 3, clique na superfície e pressione E. Arraste um dos três eixos. Com Snap ligado, o giro avança de 15 em 15 graus e a escala muda de 10 em 10%. Nas vistas 2D, arraste o marcador horizontalmente para girar no plano da vista ou redimensionar uniformemente. Para girar a face no próprio plano use Ctrl+T e escolha Normal da face. O comando numérico ignora o Snap.

O pivô é a média dos vértices selecionados. Para girar ou redimensionar vértices no modo V, selecione dois ou mais com Ctrl+clique. Um vértice isolado pode ser movido com W. As faces vizinhas acompanham os vértices compartilhados. Ângulos grandes podem causar interseções. Use Ctrl+Z para desfazer.

**Exercício rápido.** Abra Foundry e pressione 3. Clique na face inclinada da rampa azul na câmera. Pressione I e confirme 25%. Pressione Ctrl+E e confirme 1 stud. A face interna sobe e a borda fica no lugar. Para criar uma rampa do zero, desenhe um bloco com B, use 2 e leve uma aresta superior até a inferior correspondente. Vértices coincidentes se fundem.

**Limitações.** Bevel e Hollow exigem sólidos convexos. Inset trabalha com faces convexas. Cortes e booleanas devolvem triângulos editáveis e usam a cor da primeira peça. Use sólidos fechados nas operações booleanas. Faces torcidas podem ser trianguladas e edições extremas podem criar autointerseções. A edição de componentes grava a geometria nos eixos do mundo e recalcula o centro e as dimensões. Nas vistas 2D, pontos sobrepostos podem selecionar o primeiro candidato. Use outro ângulo para separar os alvos. Para Roblox, use glTF ou FBX. Ainda não há exportação RBXMX.

## Quatro vistas

O tema claro é o padrão. Desmarque Window > Classic theme para usar grafite. A câmera fica à esquerda em cima. Top usa X/Z, Front usa X/Y e Side usa Z/Y. Y é a altura em studs. Mova as divisórias para ajustar os tamanhos. Use Space na vista ativa ou clique duas vezes para maximizar e restaurar. O console fica em Window.

Nas vistas 2D, B desenha um retângulo. Solte o mouse para criar. Em Top, Base Y e Height configuram a altura. Em Front e Side, a altura é desenhada e Height define a espessura no eixo oculto, centrada em zero. A roda aproxima no cursor. Arraste com o botão do meio ou direito para deslocar a vista.

Use 1 e arraste uma borda ou a cruz central para mover. Arraste uma alça branca para redimensionar uma caixa sem rotação pela borda ou pelo canto. Mantenha Ctrl para selecionar várias peças ou arraste no espaço vazio para incluir as peças inteiras dentro do retângulo. Em E, arraste horizontalmente pelo contorno para girar em torno do eixo perpendicular à vista. F enquadra a seleção nas quatro vistas. Escape cancela um arraste.

Para atualizar, extraia tudo em outra pasta e abra run.bat. Evite py main.py fora do ambiente virtual. O editor lê os projetos das versões 0.1 e 0.2. Salve com outro nome para preservar o original. As versões antigas não leem o formato 2.

## Primeiro mapa

Use Ctrl+N para começar vazio. Ajuste Base Y para a elevação da base e Height para a altura da próxima peça. Pressione B, clique e arraste na grade até ver um bloco com as dimensões desejadas. Solte para confirmar. A largura e a profundidade devem ocupar pelo menos uma célula com Snap ativo. Para construir em cima de um piso com base 0 e altura 2, defina Base Y como 2.

Aperte 1 e clique em uma peça. Use W, E ou R e arraste uma linha colorida para editar um eixo. Para precisão, digite valores no Object Inspector. Position representa o centro. Size representa as dimensões locais. A rotação usa graus. Com várias peças, cada uma gira e muda de tamanho em torno do próprio centro.

| Controle | Ação |
| --- | --- |
| RMB + mouse e WASD | Olhar e voar |
| Q / E com RMB, Shift | Descer, subir e acelerar |
| Roda, roda com RMB | Avançar ou recuar, ajustar velocidade até soltar o botão direito |
| Ctrl+Home | Restaurar a velocidade de voo padrão de 16 studs/s nas preferências |
| MMB e arrastar | Deslocar câmera |
| F, Home | Enquadrar seleção ou cena, restaurar câmera |
| Ctrl + clique | Alternar peça na seleção |
| Ctrl+A, Ctrl+D, Delete | Selecionar visíveis, duplicar, excluir |
| W / E / R | Mover, rotacionar, redimensionar |
| B / 1 / Escape | Construir, selecionar, cancelar arraste |
| [ e ] | Diminuir e aumentar grade. Também há uma lista na barra superior |
| Shift+Z | Alternar wireframe triangulado |
| Ctrl+Z / Ctrl+Y | Desfazer e refazer |
| Ctrl+N / O / S com Ctrl | Novo, abrir e salvar |
| Ctrl+Shift+S | Salvar como |
| F1 | Ver controles |

O snap dos gizmos usa incrementos relativos ao início do arraste e 15 graus na rotação. Os campos numéricos permitem valores livres. Na hierarquia, desmarque para ocultar. Clique duas vezes para enquadrar. Window restaura painéis fechados.

## Arquivos e diagnóstico

O editor guarda layout, logs e uma cópia de recuperação em %USERPROFILE%\.gridform. A cada 60 segundos, se houver alterações, ele atualiza recovery.gridform. Após interrupção inesperada, aceite a recuperação e salve com outro nome. Um encerramento normal com descarte apaga a recuperação. Mantenha uma instância aberta por vez.

Se mover a instalação ou trocar de Python, feche o editor, renomeie .venv e execute run.bat novamente. Se o erro mencionar OpenGL, confira o driver da placa e editor.log. Para diagnosticar no PowerShell, use os comandos abaixo dentro da pasta extraída.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m unittest discover -v
```

## Limites e validação

Quatro vistas e brushes poligonais. O projeto salva a câmera quando você salva o arquivo. Mover só a câmera não ativa o aviso de alterações. O grid é uma referência visual de fundo. Peças sobrepostas ou faces coplanares de dois blocos podem piscar. Para visualizar a cena de exemplo, veja preview.png, composta a partir da interface Qt fora da tela e do render OpenGL separado.

A suíte usa Qt offscreen com uma superfície de teste para entrada e EGL/Mesa para o render no Linux. Falta validar a integração nativa de QOpenGLWidget com o driver Windows, o launcher e o desempenho na RX 550. O roadmap lista as fases seguintes.
