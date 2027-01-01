"""UI text is translated independently of scene labels and command identifiers."""

from PySide6.QtCore import QLibraryInfo, QSignalBlocker, QTranslator
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QToolBar,
)

from gridform.core.polygons import SHAPES
from gridform.core.units import UNITS

from .lengths import apply_unit
from .speed import SpeedSelector
from .viewportAppearence import apply as apply_viewport_appearance
from .viewportAppearence import selector as viewport_appearance_selector

LANGUAGES = {"en": "English", "pt_BR": "Português (Brasil)", "es": "Español"}
TEXT = """Model processing failed.|Falha ao processar o modelo.|Error al procesar el modelo.
Roblox · embedded RGB palette|Roblox · paleta RGB embutida|Roblox · paleta RGB integrada
Standard · material colors|Padrão · cores do material|Estándar · colores del material
Colors|Cores|Colores
FBX writer|Exportador FBX|Exportador FBX
Blender (optional)|Blender (opcional)|Blender (opcional)
Select Blender executable|Selecione o executável do Blender|Selecciona el ejecutable de Blender
Choose blender.exe from your Blender installation.|Escolha blender.exe na instalação do Blender.|Elige blender.exe en la instalación de Blender.
Exporting with Blender…|Exportando com Blender…|Exportando con Blender…
Blender did not generate an FBX.|O Blender não gerou o FBX.|Blender no generó el FBX.
File|Arquivo|Archivo
Edit|Editar|Editar
View|Exibir|Ver
Tools|Ferramentas|Herramientas
Object|Objeto|Objeto
Geometry|Geometria|Geometría
Window|Janela|Ventana
Help|Ajuda|Ayuda
Project|Projeto|Proyecto
New|Novo|Nuevo
Open|Abrir|Abrir
Import…|Importar…|Importar…
Save|Salvar|Guardar
Save As|Salvar como|Guardar como
Export glTF…|Exportar glTF…|Exportar glTF…
Export FBX…|Exportar FBX…|Exportar FBX…
Last FBX export…|Última exportação FBX…|Última exportación FBX…
Exit|Sair|Salir
Undo|Desfazer|Deshacer
Redo|Refazer|Rehacer
Select All|Selecionar tudo|Seleccionar todo
Preferences…|Preferências…|Preferencias…
Preferences|Preferências|Preferencias
Language|Idioma|Idioma
Length unit|Unidade de comprimento|Unidad de longitud
Viewport appearance|Aparência do viewport|Apariencia de la vista
4 windows|4 janelas|4 ventanas
3D Window|Janela 3D|Ventana 3D
Roblox Studs|Studs do Roblox|Studs de Roblox
Meters|Metros|Metros
Centimeters|Centímetros|Centímetros
Millimeters|Milímetros|Milímetros
Feet|Pés|Pies
Inches|Polegadas|Pulgadas
Hammer Units (16 HU = 1 ft)|Unidades Hammer (16 HU = 1 pé)|Unidades Hammer (16 HU = 1 pie)
Changing units keeps the map and export scale unchanged.|Trocar a unidade mantém o tamanho do mapa e a escala de exportação.|Cambiar la unidad conserva el tamaño del mapa y la escala de exportación.
Group|Agrupar|Agrupar
Ungroup|Desagrupar|Desagrupar
Group {n}|Grupo {n}|Grupo {n}
Duplicate|Duplicar|Duplicar
Delete|Excluir|Eliminar
Focus|Enquadrar|Encuadrar
Reset camera|Redefinir câmera|Restablecer cámara
Wireframe|Aramado|Alámbrico
Smaller grid|Diminuir grade|Reducir cuadrícula
Larger grid|Aumentar grade|Ampliar cuadrícula
Reset layout|Restaurar layout|Restablecer diseño
Maximize viewport|Maximizar vista|Maximizar vista
Controls|Controles|Controles
Classic theme|Tema clássico|Tema clásico
Scene Hierarchy|Hierarquia da cena|Jerarquía de escena
Object Inspector|Inspetor de objetos|Inspector de objetos
Console|Console|Consola
Filter brushes…|Filtrar objetos…|Filtrar objetos…
Select|Selecionar|Seleccionar
Move|Mover|Mover
Rotate|Girar|Girar
Scale|Escala|Escala
Block|Bloco|Bloque
Vertex|Vértice|Vértice
Edge|Aresta|Arista
Face|Face|Cara
Rotate component…|Girar componente…|Girar componente…
Face normal|Normal da face|Normal de la cara
Axis|Eixo|Eje
Angle (°)|Ângulo (°)|Ángulo (°)
Select at least two vertices|Selecione uma face, uma aresta ou pelo menos dois vértices|Selecciona una cara, una arista o al menos dos vértices
Select a component first|Selecione um componente primeiro|Selecciona un componente primero
Overlapping vertices|Vértices sobrepostos|Vértices superpuestos
Drag an axis|Arraste um eixo|Arrastra un eje
Clip|Cortar|Cortar
Snap|Ajustar à grade|Ajustar a cuadrícula
Base Y|Base Y|Base Y
Height|Altura|Altura
Shape|Forma|Forma
Segments|Segmentos|Segmentos
Sides for round shapes, steps for stairs|Lados de formas redondas ou degraus da escada|Lados de formas redondas o peldaños de escalera
Cylinder|Cilindro|Cilindro
Sphere|Esfera|Esfera
Wedge|Rampa|Rampa
Cone|Cone|Cono
Prism|Prisma|Prisma
Plane|Plano|Plano
Arch|Arco|Arco
Stairs|Escada|Escalera
Pyramid|Pirâmide|Pirámide
Gable roof|Telhado de duas águas|Tejado a dos aguas
Trapezoid|Trapézio|Trapecio
Door frame|Batente de porta|Marco de puerta
L wall|Parede em L|Pared en L
Curved wall|Parede curva|Pared curva
Rounded box|Bloco arredondado|Bloque redondeado
Half cylinder|Meio cilindro|Medio cilindro
Dome|Cúpula|Cúpula
Pipe|Tubo|Tubo
Torus|Toro|Toroide
Column|Coluna|Columna
Mesh|Malha|Malla
Position|Posição|Posición
Rotation °|Rotação °|Rotación °
Size|Tamanho|Tamaño
Brush color|Cor do objeto|Color del objeto
Choose color…|Escolher cor…|Elegir color…
Add texture…|Adicionar textura…|Añadir textura…
Mixed textures|Texturas diferentes|Texturas distintas
Missing|Ausente|No disponible
Play|Jogar|Jugar
Playtest|Teste do mapa|Prueba del mapa
Choose a rig|Escolha uma rig|Elige un rig
Custom rig…|Rig personalizada…|Rig personalizado…
Choose a camera|Escolha a câmera|Elige la cámara
First person|Primeira pessoa|Primera persona
Third person|Terceira pessoa|Tercera persona
Free camera|Câmera livre|Cámara libre
Select a floor before Play to start on it. Otherwise aim the editor camera at the spawn point.|Selecione o chão antes de jogar para começar sobre ele. Sem seleção, aponte a câmera do editor para onde quer nascer.|Selecciona el suelo antes de jugar para empezar encima. Sin selección, apunta la cámara del editor al punto inicial.
Free camera follows the character. Hold the right mouse button to orbit and scroll to zoom.|A câmera livre acompanha o personagem. Segure o botão direito para girar e use a roda do mouse para ajustar o zoom.|La cámara libre sigue al personaje. Mantén el botón derecho para girar y usa la rueda para ajustar el zoom.
WASD · Space to jump · 1/2/3 camera · Tab cursor|WASD · Espaço pula · 1/2/3 câmera · Tab cursor|WASD · Espacio salta · 1/2/3 cámara · Tab cursor
Respawn · R|Renascer · R|Reaparecer · R
Stop · Esc|Parar · Esc|Detener · Esc
Click to resume|Clique para continuar|Haz clic para continuar
Check model height and axes.|Confira a altura e os eixos do modelo.|Revisa la altura y los ejes del modelo.
Reference image|Imagem de referência|Imagen de referencia
Open reference…|Abrir referência…|Abrir referencia…
Fit|Ajustar|Ajustar
Clear|Limpar|Borrar
Textures|Texturas|Texturas
Texture|Textura|Textura
Tile|Repetição|Repetición
Tint|Tingimento|Tinte
Mapping|Mapeamento|Mapeado
Tile height|Altura da repetição|Altura de repetición
Tint with RGB|Tingir com RGB|Teñir con RGB
Repeat|Repetir|Repetir
Stretch|Esticar|Estirar
Remove texture|Remover textura|Quitar textura
Search textures…|Buscar texturas…|Buscar texturas…
Add images…|Adicionar imagens…|Añadir imágenes…
Images|Imagens|Imágenes
Refresh|Atualizar|Actualizar
Apply|Aplicar|Aplicar
Unreadable image|Imagem ilegível|Imagen ilegible
Choose a texture or add images to the textures folder.|Escolha uma textura ou adicione imagens à pasta textures.|Elige una textura o añade imágenes a la carpeta textures.
Extrude|Extrudar|Extruir
Inset|Inserir face|Insertar cara
Bevel|Chanfrar|Biselar
Hollow|Ocar|Ahuecar
Carve|Subtrair|Sustraer
Union|União|Unión
Intersection|Interseção|Intersección
Cycle components|Alternar componentes|Alternar componentes
Inset percentage|Percentual de recuo|Porcentaje de inserción
Outward distance in studs|Distância para fora em studs|Distancia hacia afuera en studs
Cut depth in studs|Profundidade do corte em studs|Profundidad de corte en studs
Wall thickness in studs|Espessura da parede em studs|Grosor de pared en studs
Untitled|Sem título|Sin título
Open project|Abrir projeto|Abrir proyecto
Save project|Salvar projeto|Guardar proyecto
Project error|Erro no projeto|Error de proyecto
Save changes to this project?|Salvar as alterações deste projeto?|¿Guardar los cambios de este proyecto?
Recovery|Recuperação|Recuperación
Restore the last autosave?|Restaurar o último salvamento automático?|¿Restaurar el último guardado automático?
Opened|Aberto|Abierto
Saved|Salvo|Guardado
Visibility|Visibilidade|Visibilidad
Resize|Redimensionar|Redimensionar
Name|Nome|Nombre
Color|Cor|Color
Pos|Posição|Posición
Rot|Rotação|Rotación
selected|selecionados|seleccionados
brushes|objetos|objetos
vertices|vértices|vértices
faces|faces|caras
Select one to edit transforms|Selecione um para editar|Selecciona uno para editar
camera|câmera|cámara
top (x/z)|superior (x/z)|superior (x/z)
front (x/y)|frente (x/y)|frente (x/y)
side (z/y)|lateral (z/y)|lateral (z/y)
RMB  Fly    ·    F  Frame    ·    Space  Maximize|Botão direito  Voar  ·  F  Enquadrar  ·  Espaço  Maximizar|Botón derecho  Volar  ·  F  Encuadrar  ·  Espacio  Maximizar
Reset fly speed|Restaurar velocidade de voo|Restablecer velocidad de vuelo
Fly speed|Velocidade de voo|Velocidad de vuelo
Draw the cutting line in a 2D view|Desenhe a linha de corte em uma vista 2D|Dibuja la línea de corte en una vista 2D
Import|Importar|Importar
Import model|Importar modelo|Importar modelo
3D models|Modelos 3D|Modelos 3D
Front bounds|Vista frontal|Vista frontal
Map · match detected R6|Mapa · ajustar ao R6 detectado|Mapa · ajustar al R6 detectado
Source · studs|Original · studs|Original · studs
Source · meters|Origem em metros|Origen en metros
Source · centimeters|Origem em centímetros|Origen en centímetros
Model · 5 studs tall|Modelo · altura de 5 studs (R6)|Modelo · altura de 5 studs (R6)
Map · match a known dimension|Mapa · usar uma medida conhecida|Mapa · usar una medida conocida
Manual scale|Escala manual|Escala manual
Entire scene|Cena inteira|Escena entera
Reference part|Peça de referência|Pieza de referencia
Width (X)|Largura (X)|Ancho (X)
Height (Y)|Altura (Y)|Altura (Y)
Depth (Z)|Profundidade (Z)|Profundidad (Z)
Measure|Dimensão|Dimensión
Target size|Medida desejada|Medida deseada
One factor applies to the entire scene. For a map, use a known dimension such as the height of a door.|A escala vale para a cena inteira. Para um mapa, use uma medida conhecida, como a altura de uma porta.|La escala se aplica a toda la escena. Para un mapa, usa una medida conocida, como la altura de una puerta.
Zero dimension. Choose another axis or part.|Medida zero. Escolha outro eixo ou outra peça.|Medida cero. Elige otro eje u otra pieza.
Scale factor|Fator de escala|Factor de escala
Placement|Posicionamento|Ubicación
Keep file coordinates|Manter coordenadas do arquivo|Conservar coordenadas del archivo
Center on grid at Base Y|Centralizar na grade na base Y|Centrar en la cuadrícula en la base Y
Axes|Eixos|Ejes
Y up / automatic|Y para cima / automático|Y arriba / automático
Convert Z up to Y up|Converter Z vertical em Y vertical|Convertir Z vertical en Y vertical
Static editable meshes and base colors only. Textures and animations are not imported.|Importa malhas estáticas editáveis e cores básicas. Texturas e animações ficam de fora.|Importa mallas estáticas editables y colores básicos. Se omiten las texturas y animaciones.
Reading geometry…|Lendo geometria…|Leyendo geometría…
Cancel|Cancelar|Cancelar
The model reader could not open this file.|Não foi possível abrir este modelo.|No se pudo abrir este modelo.
Imported {n} meshes|Malhas importadas: {n}|Mallas importadas: {n}
Import failed|Falha na importação|Error al importar
No triangle meshes in this file|O arquivo não contém malhas trianguláveis|El archivo no contiene mallas triangulables
Export|Exportar|Exportar
Last FBX export|Última exportação FBX|Última exportación FBX
Most recent FBX found|FBX mais recente encontrado|Último FBX encontrado
Open folder|Abrir pasta|Abrir carpeta
Copy path|Copiar caminho|Copiar ruta
Could not open folder|Não foi possível abrir a pasta|No se pudo abrir la carpeta
Folder|Pasta|Carpeta
File name|Nome do arquivo|Nombre del archivo
Browse…|Procurar…|Examinar…
Save to|Salvar em|Guardar en
Objects|Objetos|Objetos
All visible|Todos visíveis|Todos visibles
Selection only|Só a seleção|Solo selección
Choose export folder|Escolher pasta de exportação|Elegir carpeta de exportación
Replace file?|Substituir arquivo?|¿Reemplazar archivo?
Replace the existing file?|Substituir o arquivo existente?|¿Reemplazar el archivo existente?
Roblox Studio: use 1.0 and import as Studs.|Roblox Studio: use 1,0 e importe em Studs.|Roblox Studio: usa 1,0 e importa en Studs.
Choose an existing folder or paste its full path.|Escolha uma pasta existente ou cole o caminho completo.|Elige una carpeta existente o pega su ruta completa.
Enter a file name without a folder path.|Digite o nome do arquivo sem a pasta.|Escribe el nombre del archivo sin la carpeta.
Create or show a brush before exporting.|Crie ou exiba um objeto antes de exportar.|Crea o muestra un objeto antes de exportar.
No previous FBX found at a recorded location. Open your project and use File > Export FBX.|Nenhum FBX encontrado nos locais registrados. Abra o projeto e use Arquivo > Exportar FBX.|No se encontró ningún FBX en las ubicaciones registradas. Abre el proyecto y usa Archivo > Exportar FBX.
{fmt} exported|{fmt} exportado|{fmt} exportado
Exported {n} meshes.|Malhas exportadas: {n}.|Mallas exportadas: {n}.
Export failed|Falha na exportação|Error al exportar
Ready. Press B and drag on the grid to create a brush.|Pronto. Pressione B e arraste na grade para criar um objeto.|Listo. Pulsa B y arrastra en la cuadrícula para crear un objeto.
Select one visible brush|Selecione um objeto visível|Selecciona un objeto visible
Press 3 and click a face in the camera first|Pressione 3 e clique em uma face na câmera|Pulsa 3 y haz clic en una cara en la cámara
Select a closed solid with outward faces|Selecione um sólido fechado com faces para fora|Selecciona un sólido cerrado con caras hacia fuera
Empty result. Check overlap and dimensions.|Resultado vazio. Confira a sobreposição e as dimensões.|Resultado vacío. Comprueba la superposición y las dimensiones.
This tool requires a convex brush|Esta ferramenta exige um objeto convexo|Esta herramienta requiere un objeto convexo
Thickness too large|Espessura excessiva|Grosor excesivo
Choose a convex edge|Escolha uma aresta convexa|Elige una arista convexa
Select two or more solids|Selecione dois ou mais sólidos|Selecciona dos o más sólidos
Select a solid first|Selecione um sólido primeiro|Selecciona un sólido primero
The line must cross each selected solid|A linha precisa cruzar cada sólido selecionado|La línea debe cruzar cada sólido seleccionado
Inset needs a convex face|A inserção exige uma face convexa|La inserción requiere una cara convexa
Invalid coordinates or dimensions|Coordenadas ou dimensões inválidas. Confira a escala.|Coordenadas o dimensiones inválidas. Comprueba la escala.
Brush collapsed|Objeto sem dimensões suficientes. Aumente a escala.|Objeto sin dimensiones suficientes. Aumenta la escala.
Invalid or unsupported project|Projeto inválido ou incompatível|Proyecto inválido o incompatible"""
ROWS = [line.split("|") for line in TEXT.splitlines()]
TABLE = {row[0]: dict(zip(LANGUAGES, row, strict=True)) for row in ROWS}
_language = "en"
_translator = None


def t(text):
    return TABLE[text][_language] if text in TABLE else text


def apply_language(editor, code):
    global _language, _translator
    _language = code if code in LANGUAGES else "en"
    app = QApplication.instance()
    if _translator:
        app.removeTranslator(_translator)
        _translator = None
    if _language != "en":
        translator = QTranslator()
        if translator.load(
            "qtbase_" + _language, QLibraryInfo.path(QLibraryInfo.TranslationsPath)
        ):
            app.installTranslator(translator)
            _translator = translator
    editor.settings.setValue("language", _language)
    editor.settings.sync()
    for name, menu in editor.menus.items():
        menu.setTitle(t(name))
        for action in menu.actions():
            label = action.property("sourceLabel")
            if label:
                action.setText(t(label))
                action.setToolTip(t(label) + "   " + action.shortcut().toString())
    editor.reference.translate()
    for dock in editor.docks:
        dock.setWindowTitle(t(dock.objectName()))
    for bar in editor.findChildren(QToolBar):
        bar.setWindowTitle(t(bar.objectName()))
    for cls in (QLabel, QCheckBox, QPushButton):
        for control in editor.findChildren(cls):
            label = control.property("sourceLabel") or control.text()
            if label.strip() not in TABLE:
                continue
            control.setProperty("sourceLabel", label)
            control.setText(label.replace(label.strip(), t(label.strip())))
    with QSignalBlocker(editor.shape):
        for i, shape in enumerate(SHAPES):
            editor.shape.setItemText(i, t(shape))
    editor.segments.setToolTip(t("Sides for round shapes, steps for stairs"))
    editor.hierarchy.old = None
    editor.hierarchy.search.setPlaceholderText(t("Filter brushes…"))
    editor.refresh()


def preferences(editor):
    dlg = QDialog(editor)
    dlg.setWindowTitle(t("Preferences"))
    form = QFormLayout(dlg)
    choice = QComboBox()
    for key, value in LANGUAGES.items():
        choice.addItem(value, key)
    choice.setCurrentIndex(choice.findData(_language))
    form.addRow(t("Language"), choice)
    lengths = QComboBox()
    lengths.setObjectName("lengthUnit")
    for symbol, unit in UNITS.items():
        lengths.addItem(f"{t(unit.name)} · {symbol}", symbol)
    lengths.setCurrentIndex(lengths.findData(editor.view.unit.symbol))
    form.addRow(t("Length unit"), lengths)
    appearance = viewport_appearance_selector(editor.settings, t)
    form.addRow(t("Viewport appearance"), appearance)
    speed = SpeedSelector(editor.view)
    form.addRow(t("Fly speed"), speed.input)
    hint = QLabel()

    def explain():
        unit = UNITS[lengths.currentData()]
        value = unit.text(1)
        hint.setText(
            "1 stud = 28 cm"
            if unit.symbol in ("studs", "cm")
            else f"1 stud {'=' if unit.symbol in ('m', 'mm') else '≈'} {value} {unit.symbol}"
        )

    lengths.currentIndexChanged.connect(explain)
    explain()
    form.addRow(hint)
    note = QLabel(t("Changing units keeps the map and export scale unchanged."))
    note.setWordWrap(True)
    form.addRow(note)
    dlg.resize(408, 230)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    form.addRow(buttons)
    if dlg.exec():
        apply_unit(editor, lengths.currentData())
        apply_language(editor, choice.currentData())
        apply_viewport_appearance(editor, appearance.currentData())
        speed.apply(editor.settings)


def controls():
    return {
        "pt_BR": """Ctrl+I   Importar modelo. Ctrl+,   Preferências.
Ctrl+Alt+E   Exportar glTF. Ctrl+Shift+E   Exportar FBX.
B   Arraste na grade para desenhar a forma escolhida.
1   Selecionar. Ctrl+clique para selecionar mais peças.
W / E / R   Mover, girar ou redimensionar. Ctrl+T gira o componente por ângulo.
V / 2 / 3   Vértice, aresta ou face. Tab alterna entre os modos.
C   Arraste uma linha sobre o sólido em uma vista 2D para cortar.
Espaço ou clique duplo   Maximizar ou restaurar a vista.
F   Enquadrar seleção. Home restaura a câmera.
Botão direito + WASD   Voar. Q/E desce/sobe. Shift acelera.
Ctrl+Home   Restaurar velocidade de voo. Roda durante o voo ajusta só até soltar o botão direito.
Roda   Zoom. Botão do meio desloca a vista. Esc cancela.
[ / ]   Alterar grade. A rotação usa passos de 15°.
Ctrl+G   Agrupar. Ctrl+Shift+G   Desagrupar. Alt+clique   Selecionar uma peça.
Ctrl+D   Duplicar. Delete exclui. Ctrl+Z / Ctrl+Y   Desfazer/refazer.
Shift+Z   Alternar aramado.""",
        "es": """Ctrl+I   Importar modelo. Ctrl+,   Preferencias.
Ctrl+Alt+E   Exportar glTF. Ctrl+Shift+E   Exportar FBX.
B   Arrastra en la cuadrícula para dibujar la forma elegida.
1   Seleccionar. Ctrl+clic para seleccionar más piezas.
W / E / R   Mover, girar o cambiar el tamaño. Ctrl+T gira el componente por ángulo.
V / 2 / 3   Vértice, arista o cara. Tab alterna los modos.
C   Arrastra una línea sobre el sólido en una vista 2D para cortar.
Espacio o doble clic   Maximizar o restaurar la vista.
F   Encuadrar selección. Home restablece la cámara.
Botón derecho + WASD   Volar. Q/E baja/sube. Shift acelera.
Ctrl+Home   Restablecer velocidad de vuelo. La rueda ajusta la velocidad hasta soltar el botón derecho.
Rueda   Zoom. Botón central desplaza la vista. Esc cancela.
[ / ]   Cambiar cuadrícula. La rotación usa pasos de 15°.
Ctrl+G   Agrupar. Ctrl+Shift+G   Desagrupar. Alt+clic   Seleccionar una pieza.
Ctrl+D   Duplicar. Delete elimina. Ctrl+Z / Ctrl+Y   Deshacer/rehacer.
Shift+Z   Alternar vista alámbrica.""",
    }.get(_language)
