/* USB Screen - traducao do editor (pt / en / es / zh).
 * A interface e escrita em portugues; este arquivo traduz o que aparece na tela:
 * textos, dicas (title), placeholders, opcoes, blocos de ajuda e as caixas alert/confirm/prompt.
 * Texto que nao estiver no dicionario continua em portugues (nada quebra).
 */
(function () {
  const LANGS = {pt: "Português", en: "English", es: "Español", zh: "中文"};

  // texto em portugues -> [en, es, zh]
  const D = {
    // topo
    "Layout": ["Layout", "Diseño", "布局"],
    "☰ Layouts": ["☰ Layouts", "☰ Diseños", "☰ 布局"],
    "Novo": ["New", "Nuevo", "新建"],
    "Salvar": ["Save", "Guardar", "保存"],
    "Salvar e aplicar na tela": ["Save and apply to screen", "Guardar y aplicar a la pantalla", "保存并应用到屏幕"],
    "Excluir": ["Delete", "Eliminar", "删除"],
    "↶ Desfazer": ["↶ Undo", "↶ Deshacer", "↶ 撤销"],
    "↷ Refazer": ["↷ Redo", "↷ Rehacer", "↷ 重做"],
    "Orientação": ["Orientation", "Orientación", "方向"],
    "Tela": ["Screen", "Pantalla", "屏幕"],
    "Retrato": ["Portrait", "Vertical", "竖屏"],
    "Paisagem": ["Landscape", "Horizontal", "横屏"],
    '2.1" / 2.8" redonda (480x480)': ['2.1" / 2.8" round (480x480)', '2.1" / 2.8" redonda (480x480)', '2.1" / 2.8" 圆形 (480x480)'],
    "Tamanho da tela deste layout. Numa tela de outro tamanho a imagem é ajustada (escala, centralizada).": ["Screen size of this layout. On a screen of another size the image is fitted (scaled, centered).", "Tamaño de pantalla de este diseño. En una pantalla de otro tamaño la imagen se ajusta (escala, centrada).", "此布局的屏幕尺寸。在其他尺寸的屏幕上，图像会自动缩放并居中。"],
    "Retrato 320x480": ["Portrait 320x480", "Vertical 320x480", "竖屏 320x480"],
    "Paisagem 480x320": ["Landscape 480x320", "Horizontal 480x320", "横屏 480x320"],
    "Retrato invertido": ["Portrait (flipped)", "Vertical invertido", "竖屏（翻转）"],
    "Paisagem invertida": ["Landscape (flipped)", "Horizontal invertido", "横屏（翻转）"],
    "Brilho": ["Brightness", "Brillo", "亮度"],
    "Fundo": ["Background", "Fondo", "背景"],
    "Atualiza dados (s)": ["Data refresh (s)", "Actualizar datos (s)", "数据刷新（秒）"],
    "Zoom": ["Zoom", "Zoom", "缩放"],
    "Grade": ["Grid", "Cuadrícula", "网格"],
    "Snap": ["Snap", "Ajuste", "吸附"],
    "Contornos": ["Outlines", "Contornos", "轮廓"],
    // Apoiar (doacao)
    "☕ Apoiar": ["☕ Support", "☕ Apoyar", "☕ 支持"],
    "O app é grátis; se ele te ajuda, dá pra apoiar com um café": ["The app is free; if it helps you, you can support it with a coffee", "La app es gratis; si te ayuda, puedes apoyarla con un café", "本应用免费；如果它对你有帮助，可以请我喝杯咖啡支持一下"],
    "☕ Apoiar o USB Screen": ["☕ Support USB Screen", "☕ Apoyar USB Screen", "☕ 支持 USB Screen"],
    "O app é grátis e continua grátis. Se ele te ajuda, um café ajuda a manter o projeto vivo.": ["The app is free and will stay free. If it helps you, a coffee helps keep the project alive.", "La app es gratis y seguirá siéndolo. Si te ayuda, un café ayuda a mantener vivo el proyecto.", "本应用免费，并将一直免费。如果它对你有帮助，一杯咖啡能让项目继续下去。"],
    "· cartão ou PayPal, de qualquer país": ["· card or PayPal, from any country", "· tarjeta o PayPal, desde cualquier país", "· 银行卡或 PayPal，任何国家均可"],
    "☕ Abrir a página no Ko-fi": ["☕ Open the Ko-fi page", "☕ Abrir la página en Ko-fi", "☕ 打开 Ko-fi 页面"],
    "abre no navegador": ["opens in your browser", "se abre en el navegador", "在浏览器中打开"],
    // Sobre
    "Sobre": ["About", "Acerca de", "关于"],
    "Versão, licença e atualizações": ["Version, license and updates", "Versión, licencia y actualizaciones", "版本、许可证和更新"],
    "Licença": ["License", "Licencia", "许可证"],
    "Software livre e de código aberto, sob a licença GNU GPL versão 3 (ou posterior): você pode usar, estudar, modificar e redistribuir, desde que as cópias e versões modificadas sigam a mesma licença. É fornecido sem nenhuma garantia.": ["Free and open-source software under the GNU GPL version 3 (or later): you may use, study, modify and redistribute it, as long as copies and modified versions keep the same license. It comes with no warranty.", "Software libre y de código abierto bajo la licencia GNU GPL versión 3 (o posterior): puedes usarlo, estudiarlo, modificarlo y redistribuirlo, siempre que las copias y versiones modificadas mantengan la misma licencia. Se ofrece sin ninguna garantía.", "自由开源软件，采用 GNU GPL 第 3 版（或更高版本）许可：你可以使用、研究、修改和再分发，但副本和修改版必须沿用相同许可。本软件不提供任何担保。"],
    "Ver licença (GPL-3.0)": ["View license (GPL-3.0)", "Ver licencia (GPL-3.0)", "查看许可证 (GPL-3.0)"],
    "Componentes de terceiros": ["Third-party components", "Componentes de terceros", "第三方组件"],
    "Código-fonte no GitHub": ["Source code on GitHub", "Código fuente en GitHub", "GitHub 上的源代码"],
    "Atualizações": ["Updates", "Actualizaciones", "更新"],
    "Verificar agora": ["Check now", "Comprobar ahora", "立即检查"],
    "Verificando…": ["Checking…", "Comprobando…", "正在检查…"],
    "✓ Você está na versão mais recente": ["✓ You're on the latest version", "✓ Tienes la versión más reciente", "✓ 已是最新版本"],
    "Não deu pra verificar agora (sem internet?)": ["Couldn't check right now (no internet?)", "No se pudo comprobar ahora (¿sin internet?)", "暂时无法检查（没有网络？）"],
    "⬇ Baixar": ["⬇ Download", "⬇ Descargar", "⬇ 下载"],
    "\"Turing\" e outros nomes de produtos são marcas dos seus donos; este projeto não tem ligação com nenhum fabricante de tela.": ["\"Turing\" and other product names are trademarks of their respective owners; this project is not affiliated with any screen manufacturer.", "\"Turing\" y otros nombres de productos son marcas de sus dueños; este proyecto no tiene relación con ningún fabricante de pantallas.", "“Turing”及其他产品名称是其各自所有者的商标；本项目与任何屏幕制造商均无关联。"],
    "Desligar editor": ["Close editor", "Cerrar editor", "关闭编辑器"],
    "Idioma": ["Language", "Idioma", "语言"],
    // secoes
    "Adicionar widget": ["Add widget", "Añadir widget", "添加组件"],
    "Widgets na tela": ["Widgets on screen", "Widgets en pantalla", "屏幕上的组件"],
    "Propriedades": ["Properties", "Propiedades", "属性"],
    "Paleta": ["Palette", "Paleta", "调色板"],
    "Dados ao vivo": ["Live data", "Datos en vivo", "实时数据"],
    "Selecione um widget.": ["Select a widget.", "Selecciona un widget.", "请选择一个组件。"],
    // tipos de widget
    "Relógio": ["Clock", "Reloj", "时钟"],
    "Data": ["Date", "Fecha", "日期"],
    "Texto / valor": ["Text / value", "Texto / valor", "文本 / 数值"],
    "Barra": ["Bar", "Barra", "进度条"],
    "Arco": ["Arc", "Arco", "弧形"],
    "Círculo": ["Ring", "Círculo", "圆环"],
    "Gráfico": ["Graph", "Gráfico", "图表"],
    "Núcleos CPU": ["CPU cores", "Núcleos CPU", "CPU 核心"],
    "Caixa": ["Box", "Caja", "方框"],
    "Imagem": ["Image", "Imagen", "图片"],
    "GIF": ["GIF", "GIF", "GIF"],
    // propriedades
    "X": ["X", "X", "X"], "Y": ["Y", "Y", "Y"],
    "Largura": ["Width", "Ancho", "宽度"],
    "Altura": ["Height", "Alto", "高度"],
    "Visível": ["Visible", "Visible", "可见"],
    "Formato (strftime)": ["Format (strftime)", "Formato (strftime)", "格式 (strftime)"],
    "Fonte px": ["Font px", "Fuente px", "字号 px"],
    "Negrito": ["Bold", "Negrita", "粗体"],
    "Cor": ["Color", "Color", "颜色"],
    "Cor do número": ["Number color", "Color del número", "数字颜色"],
    "Cor secundária": ["Secondary color", "Color secundario", "次要颜色"],
    "Ícones": ["Icons", "Iconos", "图标"],
    "colorido": ["color", "color", "彩色"],
    "monocromático": ["monochrome", "monocromo", "单色"],
    "minimalista": ["minimal (line)", "minimalista (trazo)", "极简（线条）"],
    "minimalista colorido": ["minimal with color", "minimalista a color", "极简彩色"],
    "Cor (monocromático e minimalista)": ["Color (monochrome and minimal)", "Color (monocromo y minimalista)", "颜色（单色和极简）"],
    "Mostrar condição": ["Show condition", "Mostrar condición", "显示天气状况"],
    "Mostrar máx/mín e chuva": ["Show high/low and rain", "Mostrar máx/mín y lluvia", "显示最高/最低和降雨"],
    "Dias": ["Days", "Días", "天数"],
    "Começar amanhã": ["Start tomorrow", "Empezar mañana", "从明天开始"],
    "Clima agora": ["Weather now", "Clima actual", "当前天气"],
    "Ícone do clima": ["Weather icon", "Icono del clima", "天气图标"],
    "Clima: dado": ["Weather: value", "Clima: dato", "天气：数据"],
    "Geral": ["General", "General", "常规"],
    "Nome": ["Name", "Nombre", "名称"],
    "Duplo clique pra renomear": ["Double-click to rename", "Doble clic para renombrar", "双击重命名"],
    "Duplo clique (ou ✎) pra renomear": ["Double-click (or ✎) to rename", "Doble clic (o ✎) para renombrar", "双击（或 ✎）重命名"],
    "Renomear": ["Rename", "Renombrar", "重命名"],
    "O USB Screen foi atualizado. Recarregue o editor pra ver as novidades.": ["USB Screen was updated. Reload the editor to see what's new.", "USB Screen se actualizó. Recarga el editor para ver las novedades.", "USB Screen 已更新。请重新加载编辑器查看新功能。"],
    "Salvar e recarregar": ["Save and reload", "Guardar y recargar", "保存并重新加载"],
    "Depois": ["Later", "Después", "稍后"],
    "Mídia": ["Media", "Multimedia", "媒体"],
    "Tocando agora": ["Now playing", "Reproduciendo", "正在播放"],
    "Mídia: capa": ["Media: cover", "Multimedia: portada", "媒体：封面"],
    "Mídia: dado": ["Media: value", "Multimedia: dato", "媒体：数据"],
    "Mídia: progresso": ["Media: progress", "Multimedia: progreso", "媒体：进度"],
    "Título": ["Title", "Título", "标题"],
    "Artista": ["Artist", "Artista", "艺术家"],
    "Álbum": ["Album", "Álbum", "专辑"],
    "App": ["App", "App", "应用"],
    "Tempo (1:23 / 3:45)": ["Time (1:23 / 3:45)", "Tiempo (1:23 / 3:45)", "时间（1:23 / 3:45）"],
    "Tempo decorrido": ["Elapsed time", "Tiempo transcurrido", "已播放时间"],
    "Tempo restante": ["Remaining time", "Tiempo restante", "剩余时间"],
    "Capa": ["Cover", "Portada", "封面"],
    "Barra de progresso": ["Progress bar", "Barra de progreso", "进度条"],
    "Peças soltas:": ["Single pieces:", "Piezas sueltas:", "单独组件："],
    "Ler o que está tocando no Windows": ["Read what's playing in Windows", "Leer lo que suena en Windows", "读取 Windows 正在播放的内容"],
    "Aviso de chuva chegando": ["Rain coming alert", "Aviso de lluvia", "降雨提醒"],
    "Mostrar capa": ["Show cover", "Mostrar portada", "显示封面"],
    "Mostrar artista": ["Show artist", "Mostrar artista", "显示艺术家"],
    "Recuperar": ["Recover", "Recuperar", "恢复"],
    "Esta página foi aberta como arquivo. Abra o editor pelo atalho USB Screen (ou start-editor.bat na pasta do programa).": ["This page was opened as a file. Open the editor from the USB Screen shortcut (or start-editor.bat in the program folder).", "Esta página se abrió como archivo. Abre el editor desde el acceso directo USB Screen (o start-editor.bat en la carpeta del programa).", "此页面是以文件方式打开的。请通过 USB Screen 快捷方式（或程序文件夹中的 start-editor.bat）打开编辑器。"],
    "Descartar": ["Discard", "Descartar", "丢弃"],
    "Sem conexão com o servidor do editor: as mudanças não vão pra tela nem são salvas (ficam guardadas aqui). Abra o editor de novo pelo ícone da bandeja ou pelo atalho USB Screen.": ["No connection to the editor server: changes are not sent to the screen or saved (they are kept here). Open the editor again from the tray icon or the USB Screen shortcut.", "Sin conexión con el servidor del editor: los cambios no van a la pantalla ni se guardan (quedan guardados aquí). Abre el editor de nuevo desde el icono de la bandeja o el acceso directo USB Screen.", "与编辑器服务器的连接已断开：更改不会发送到屏幕，也不会保存（已暂存在这里）。请从托盘图标或 USB Screen 快捷方式重新打开编辑器。"],
    "Não consegui falar com o servidor do editor (ele está desligado). Suas alterações ficam guardadas: abra o editor de novo pelo ícone da bandeja ou pelo atalho USB Screen.": ["Could not reach the editor server (it is off). Your changes are kept: open the editor again from the tray icon or the USB Screen shortcut.", "No pude conectar con el servidor del editor (está apagado). Tus cambios quedan guardados: abre el editor de nuevo desde el icono de la bandeja o el acceso directo USB Screen.", "无法连接编辑器服务器（已关闭）。你的更改已暂存：请从托盘图标或 USB Screen 快捷方式重新打开编辑器。"],
    "Mostrar app": ["Show app", "Mostrar app", "显示应用"],
    "Rolar texto comprido": ["Scroll long text", "Desplazar texto largo", "滚动长文本"],
    "Mostrar progresso": ["Show progress", "Mostrar progreso", "显示进度"],
    "Ocultar quando nada tocar": ["Hide when nothing is playing", "Ocultar cuando no suene nada", "无播放时隐藏"],
    "Cor do progresso": ["Progress color", "Color del progreso", "进度颜色"],
    "Ajuste": ["Fit", "Ajuste", "适应"],
    "preencher (corta as bordas)": ["fill (crops the edges)", "rellenar (recorta los bordes)", "填充（裁剪边缘）"],
    "inteira (sem cortar)": ["whole (no cropping)", "entera (sin recortar)", "完整（不裁剪）"],
    "Mídia título": ["Media title", "Título (multimedia)", "媒体标题"],
    "Mídia artista": ["Media artist", "Artista (multimedia)", "媒体艺术家"],
    "Mídia app": ["Media app", "App (multimedia)", "媒体应用"],
    "Mídia tocando (vazio se parado)": ["Media playing (empty when stopped)", "Multimedia sonando (vacío si está parado)", "媒体播放中（停止时为空）"],
    "Mostrar quando": ["Show when", "Mostrar cuando", "显示条件"],
    "(sempre)": ["(always)", "(siempre)", "（始终）"],
    "Condição": ["Condition", "Condición", "条件"],
    "Valor": ["Value", "Valor", "值"],
    "tiver valor": ["has a value", "tenga valor", "有值"],
    "estiver sem valor": ["has no value", "esté sin valor", "无值"],
    "for maior que": ["is greater than", "sea mayor que", "大于"],
    "for menor que": ["is less than", "sea menor que", "小于"],
    "for igual a": ["equals", "sea igual a", "等于"],
    "for diferente de": ["is not", "sea distinto de", "不等于"],
    "Mostrar": ["Show", "Mostrar", "显示"],
    "Ocultar": ["Hide", "Ocultar", "隐藏"],
    "Exportar": ["Export", "Exportar", "导出"],
    "Importar…": ["Import…", "Importar…", "导入…"],
    "Gera um arquivo .usbscreen com o layout e os GIFs/imagens dele": ["Creates a .usbscreen file with the layout and its GIFs/images", "Genera un archivo .usbscreen con el diseño y sus GIF/imágenes", "生成包含布局及其 GIF/图片的 .usbscreen 文件"],
    "Abrir um arquivo .usbscreen exportado (layout + GIFs/imagens)": ["Open an exported .usbscreen file (layout + GIFs/images)", "Abrir un archivo .usbscreen exportado (diseño + GIF/imágenes)", "打开导出的 .usbscreen 文件（布局 + GIF/图片）"],
    "arquivo grande demais": ["file too large", "archivo demasiado grande", "文件过大"],
    "nao e um arquivo .usbscreen valido": ["not a valid .usbscreen file", "no es un archivo .usbscreen válido", "不是有效的 .usbscreen 文件"],
    "arquivo vazio ou grande demais": ["file empty or too large", "archivo vacío o demasiado grande", "文件为空或过大"],
    "Clima": ["Weather", "Clima", "天气"],
    "Temperatura": ["Temperature", "Temperatura", "温度"],
    "Sensação térmica": ["Feels like", "Sensación térmica", "体感温度"],
    "Máx/mín": ["High/low", "Máx/mín", "最高/最低"],
    "Máxima": ["High", "Máxima", "最高"],
    "Mínima": ["Low", "Mínima", "最低"],
    "Condição": ["Condition", "Condición", "天气状况"],
    "Chance de chuva": ["Chance of rain", "Probabilidad de lluvia", "降雨概率"],
    "Umidade": ["Humidity", "Humedad", "湿度"],
    "Vento": ["Wind", "Viento", "风速"],
    "Cidade": ["City", "Ciudad", "城市"],
    "Dado": ["Value", "Dato", "数据"],
    "Dia (máx/mín, condição, chuva)": ["Day (high/low, condition, rain)", "Día (máx/mín, condición, lluvia)", "日期（最高/最低、天气状况、降雨）"],
    "Fonte px (máxima)": ["Font px (max)", "Fuente px (máx.)", "字号 px（最大）"],
    "Dados soltos (cada um numa caixa, a fonte se ajusta):": ["Single values (each in its own box, the font adjusts):", "Datos sueltos (cada uno en su caja, la fuente se ajusta):", "单项数据（各自一个框，字号自动调整）："],
    "A cidade fica no botão ☀ Clima, no topo.": ["The city is set in the ☀ Weather button at the top.", "La ciudad se elige en el botón ☀ Clima, arriba.", "城市在顶部的 ☀ 天气 按钮中设置。"],
    "Mostrar": ["Show", "Mostrar", "显示"],
    "Cor (modo monocromático)": ["Color (monochrome mode)", "Color (modo monocromo)", "颜色（单色模式）"],
    "automática": ["automatic", "automática", "自动"],
    "horizontal": ["horizontal", "horizontal", "横向"],
    "vertical": ["vertical", "vertical", "纵向"],
    "agora": ["now", "ahora", "现在"],
    "amanhã": ["tomorrow", "mañana", "明天"],
    "Previsão": ["Forecast", "Pronóstico", "天气预报"],
    "☀ Clima": ["☀ Weather", "☀ Clima", "☀ 天气"],
    "Cidade da previsão do tempo (vale pra todos os layouts)": ["Weather forecast city (applies to every layout)", "Ciudad del pronóstico (vale para todos los diseños)", "天气预报城市（适用于所有布局）"],
    "Vale pra todos os layouts. Use os widgets \"Clima agora\" e \"Previsão\", ou as fontes de dado de clima. Dados da Open-Meteo, atualizados a cada 15 min.": ["Applies to every layout. Use the \"Weather now\" and \"Forecast\" widgets, or the weather data sources. Data from Open-Meteo, updated every 15 min.", "Vale para todos los diseños. Usa los widgets \"Clima actual\" y \"Pronóstico\", o las fuentes de datos de clima. Datos de Open-Meteo, actualizados cada 15 min.", "适用于所有布局。使用“当前天气”和“天气预报”组件，或天气数据源。数据来自 Open-Meteo，每 15 分钟更新。"],
    "Cidade:": ["City:", "Ciudad:", "城市："],
    "Nenhuma cidade escolhida.": ["No city selected.", "Ninguna ciudad elegida.", "尚未选择城市。"],
    "buscando o clima…": ["fetching the weather…", "obteniendo el clima…", "正在获取天气…"],
    "Digite a cidade": ["Type the city", "Escribe la ciudad", "输入城市"],
    "Buscar": ["Search", "Buscar", "搜索"],
    "Remover cidade": ["Remove city", "Quitar ciudad", "移除城市"],
    "nenhuma cidade encontrada": ["no city found", "ninguna ciudad encontrada", "未找到城市"],
    "Clima temperatura": ["Weather temperature", "Temperatura (clima)", "天气温度"],
    "Clima sensação": ["Weather feels like", "Sensación térmica", "体感温度"],
    "Clima umidade": ["Weather humidity", "Humedad", "湿度"],
    "Clima vento": ["Weather wind", "Viento", "风速"],
    "Clima chance de chuva hoje": ["Chance of rain today", "Probabilidad de lluvia hoy", "今日降雨概率"],
    "Clima máxima hoje": ["High today", "Máxima hoy", "今日最高"],
    "Clima mínima hoje": ["Low today", "Mínima hoy", "今日最低"],
    "Clima condição": ["Weather condition", "Condición del clima", "天气状况"],
    "Clima cidade": ["Weather city", "Ciudad del clima", "天气城市"],
    "Cor do trilho": ["Track color", "Color de la pista", "轨道颜色"],
    "Alinhar": ["Align", "Alinear", "对齐"],
    "Prefixo": ["Prefix", "Prefijo", "前缀"],
    "Texto (antes do valor)": ["Text (before the value)", "Texto (antes del valor)", "文字（显示在数值前）"],
    "Formato da hora": ["Time format", "Formato de hora", "时间格式"],
    "seguir o Windows": ["follow Windows", "seguir Windows", "跟随 Windows"],
    "24 horas (15:45)": ["24-hour (15:45)", "24 horas (15:45)", "24 小时制 (15:45)"],
    "12 horas (3:45 PM)": ["12-hour (3:45 PM)", "12 horas (3:45 PM)", "12 小时制 (3:45 PM)"],
    "Editar o texto": ["Edit the text", "Editar el texto", "编辑文字"],
    "Duplo clique (ou ✎) pra editar o texto": ["Double-click (or ✎) to edit the text", "Doble clic (o ✎) para editar el texto", "双击（或 ✎）编辑文字"],
    "texto na tela": ["text on screen", "texto en pantalla", "屏幕上的文字"],
    "Fonte de dado": ["Data source", "Fuente de datos", "数据源"],
    "Ocultar sem valor": ["Hide when empty", "Ocultar sin valor", "无数据时隐藏"],
    "Cores de alerta": ["Alert colors", "Colores de alerta", "警报颜色"],
    "Formato ex. {v:.0f}%": ["Format e.g. {v:.0f}%", "Formato ej. {v:.0f}%", "格式 例如 {v:.0f}%"],
    "Rótulo": ["Label", "Etiqueta", "标签"],
    "Subtexto (fonte)": ["Subtext (source)", "Subtexto (fuente)", "副文本（数据源）"],
    "Mostrar valor": ["Show value", "Mostrar valor", "显示数值"],
    "Espessura": ["Thickness", "Grosor", "粗细"],
    "Preencher": ["Fill area", "Rellenar", "填充"],
    "Janela (s)": ["Window (s)", "Ventana (s)", "时间窗（秒）"],
    "Preenchimento": ["Fill", "Relleno", "填充色"],
    "Borda": ["Border", "Borde", "边框"],
    "Raio": ["Radius", "Radio", "圆角"],
    "Margem interna": ["Inner margin", "Margen interno", "内边距"],
    "Ocultar quando os filhos estiverem sem valor": ["Hide when children have no data", "Ocultar cuando los hijos no tengan datos", "子组件无数据时隐藏"],
    "Arquivo": ["File", "Archivo", "文件"],
    "Manter proporção": ["Keep aspect ratio", "Mantener proporción", "保持比例"],
    "Conteúdo na caixa": ["Content align", "Contenido en la caja", "内容对齐"],
    "Conteúdo vertical": ["Content vertical", "Contenido vertical", "内容垂直对齐"],
    "Procurar…": ["Browse…", "Buscar…", "浏览…"],
    "(nenhuma)": ["(none)", "(ninguna)", "（无）"],
    "left": ["left", "izquierda", "左"], "center": ["center", "centro", "居中"], "right": ["right", "derecha", "右"],
    "top": ["top", "arriba", "上"], "middle": ["middle", "medio", "中"], "bottom": ["bottom", "abajo", "下"],
    "Posicionar na página": ["Position on page", "Posicionar en la página", "在页面中定位"],
    "Posicionar na página (o grupo todo)": ["Position on page (whole group)", "Posicionar en la página (todo el grupo)", "在页面中定位（整组）"],
    "Posicionar na caixa pai": ["Position in parent box", "Posicionar en la caja padre", "在父方框中定位"],
    "Posicionar na caixa pai (o grupo todo)": ["Position in parent box (whole group)", "Posicionar en la caja padre (todo el grupo)", "在父方框中定位（整组）"],
    "◧ esq.": ["◧ left", "◧ izq.", "◧ 左"], "◫ centro": ["◫ center", "◫ centro", "◫ 居中"], "◨ dir.": ["◨ right", "◨ der.", "◨ 右"],
    "⬒ topo": ["⬒ top", "⬒ arriba", "⬒ 顶部"], "⬚ meio": ["⬚ middle", "⬚ medio", "⬚ 中间"], "⬓ baixo": ["⬓ bottom", "⬓ abajo", "⬓ 底部"],
    "▲ ordem": ["▲ order", "▲ orden", "▲ 上移"], "▼ ordem": ["▼ order", "▼ orden", "▼ 下移"],
    "Duplicar": ["Duplicate", "Duplicar", "复制"],
    "Remover": ["Remove", "Quitar", "移除"],
    // fontes de dado (vem do servidor)
    "CPU uso": ["CPU usage", "Uso de CPU", "CPU 使用率"],
    "CPU clock": ["CPU clock", "Reloj de CPU", "CPU 频率"],
    "CPU temperatura": ["CPU temperature", "Temperatura de CPU", "CPU 温度"],
    "GPU uso": ["GPU usage", "Uso de GPU", "GPU 使用率"],
    "GPU temperatura": ["GPU temperature", "Temperatura de GPU", "GPU 温度"],
    "GPU hot spot": ["GPU hot spot", "Punto caliente GPU", "GPU 热点"],
    "GPU memoria temp": ["GPU memory temp", "Temp. memoria GPU", "GPU 显存温度"],
    "GPU VRAM usada": ["GPU VRAM used", "VRAM GPU usada", "GPU 已用显存"],
    "GPU VRAM %": ["GPU VRAM %", "VRAM GPU %", "GPU 显存 %"],
    "RAM %": ["RAM %", "RAM %", "内存 %"],
    "RAM usada/total": ["RAM used/total", "RAM usada/total", "内存 已用/总计"],
    "Disco C: %": ["Disk C: %", "Disco C: %", "磁盘 C: %"],
    "Disco leitura": ["Disk read", "Lectura de disco", "磁盘读取"],
    "Disco escrita": ["Disk write", "Escritura de disco", "磁盘写入"],
    "Disco R/W": ["Disk R/W", "Disco L/E", "磁盘 读/写"],
    "Rede download": ["Network download", "Descarga de red", "网络下载"],
    "Rede upload": ["Network upload", "Subida de red", "网络上传"],
    "Rede down/up": ["Network down/up", "Red bajada/subida", "网络 下载/上传"],
    "Uptime": ["Uptime", "Tiempo encendido", "运行时间"],
    "FPS (RTSS)": ["FPS (RTSS)", "FPS (RTSS)", "帧率 (RTSS)"],
    "Jogo (RTSS)": ["Game (RTSS)", "Juego (RTSS)", "游戏 (RTSS)"],
    // paleta / cores
    "Na tela": ["On screen", "En pantalla", "屏幕上"],
    "Recentes": ["Recent", "Recientes", "最近"],
    "nenhuma ainda": ["none yet", "ninguno aún", "暂无"],
    "salvar…": ["save…", "guardar…", "保存…"],
    "Clique numa cor pra aplicar no último campo de cor selecionado. Em Recentes e nas paletas salvas, o × (ou botão direito) remove a cor.":
      ["Click a color to apply it to the last selected color field. In Recent and saved palettes, × (or right-click) removes the color.",
       "Haz clic en un color para aplicarlo al último campo de color seleccionado. En Recientes y paletas guardadas, × (o clic derecho) quita el color.",
       "点击颜色即可应用到最近选择的颜色字段。在“最近”和已保存的调色板中，点 ×（或右键）可删除颜色。"],
    "Cancelar": ["Cancel", "Cancelar", "取消"],
    "OK": ["OK", "Aceptar", "确定"],
    "Cores fixas (coleção)": ["Fixed colors (collection)", "Colores fijos (colección)", "固定颜色（合集）"],
    // alertas
    "Spotify, YouTube no navegador, players… Desligado, a capa, o título e a barra de progresso da música param de aparecer.": ["Spotify, YouTube in the browser, players… When off, the music cover, title and progress bar stop showing.", "Spotify, YouTube en el navegador, reproductores… Si está apagado, la portada, el título y la barra de progreso de la música dejan de aparecer.", "Spotify、浏览器中的 YouTube、播放器… 关闭后，音乐封面、标题和进度条将不再显示。"],
    "A leitura do que está tocando liga e desliga no botão Alertas e notificações.": ["Turn now-playing reading on or off in the Alerts and notifications button.", "La lectura de lo que suena se activa o desactiva en el botón Alertas y notificaciones.", "在 警报和通知 按钮中开启或关闭正在播放内容的读取。"],
    "Música": ["Music", "Música", "音乐"],
    "Alertas e notificações": ["Alerts and notifications", "Alertas y notificaciones", "警报和通知"],
    "Temperatura, chuva e outros avisos (valem pra todos os layouts)": ["Temperature, rain and other alerts (apply to every layout)", "Temperatura, lluvia y otros avisos (valen para todos los diseños)", "温度、降雨等提醒（适用于所有布局）"],
    "Valem pra todos os layouts. O aviso aparece embaixo na USB Screen, em cima do gráfico de CPU quando o layout tem um.": ["They apply to every layout. The alert shows at the bottom of the USB Screen, over the CPU graph when the layout has one.", "Valen para todos los diseños. El aviso aparece abajo en la USB Screen, sobre el gráfico de CPU cuando el diseño tiene uno.", "适用于所有布局。提醒显示在 USB Screen 底部；如果布局有 CPU 图表，则覆盖在图表上。"],
    "Widgets com essas fontes mudam de cor; no nível crítico o aviso pisca.": ["Widgets with these sources change color; at the critical level the alert blinks.", "Los widgets con estas fuentes cambian de color; en el nivel crítico el aviso parpadea.", "使用这些数据源的组件会变色；达到临界值时提醒会闪烁。"],
    "Aparece quando a chuva estiver a até ~1 h. A cidade fica no botão ☀ Clima.": ["Shows when rain is up to ~1 h away. The city is set in the ☀ Weather button.", "Aparece cuando la lluvia esté a ~1 h o menos. La ciudad está en el botón ☀ Clima.", "预计约 1 小时内下雨时显示。城市在 ☀ 天气 按钮中设置。"],
    "O aviso de chuva fica no botão Alertas e notificações.": ["The rain alert is in the Alerts and notifications button.", "El aviso de lluvia está en el botón Alertas y notificaciones.", "降雨提醒在 警报和通知 按钮中。"],
    "Chuva": ["Rain", "Lluvia", "降雨"],
    "Alertas ligados": ["Alerts on", "Alertas activadas", "启用警报"],
    "Tarja piscando no nível crítico": ["Blinking banner at critical level", "Franja parpadeante en nivel crítico", "临界时闪烁横幅"],
    "Vários sensores: alternar um por vez (1/X)": ["Several sensors: rotate one at a time (1/X)", "Varios sensores: alternar uno a la vez (1/X)", "多个传感器：逐个轮流显示 (1/X)"],
    "Atenção °C": ["Warning °C", "Atención °C", "警告 °C"],
    "Crítico °C": ["Critical °C", "Crítico °C", "临界 °C"],
    "CPU": ["CPU", "CPU", "CPU"],
    "GPU núcleo": ["GPU core", "Núcleo GPU", "GPU 核心"],
    "GPU memória": ["GPU memory", "Memoria GPU", "GPU 显存"],
    // gerenciador de layouts
    "Layouts": ["Layouts", "Diseños", "布局"],
    "Fechar": ["Close", "Cerrar", "关闭"],
    "Editar": ["Edit", "Editar", "编辑"],
    "Aplicar na tela": ["Apply to screen", "Aplicar a la pantalla", "应用到屏幕"],
    "Ver na tela (20 s)": ["Show on screen (20 s)", "Ver en pantalla (20 s)", "在屏幕上查看（20 秒）"],
    // abas Layouts / Tema
    "← O que aparece": ["← What shows", "← Qué se muestra", "← 显示内容"],
    "Voltar pra escolha do layout de cada momento": ["Back to choosing the layout for each moment", "Volver a elegir el diseño de cada momento", "返回为每个场景选择布局"],
    "Editando": ["Editing", "Editando", "正在编辑"],
    "✓ em uso": ["✓ in use", "✓ en uso", "✓ 使用中"],
    "clique pra usar este tema em todas as telas": ["click to use this theme on every screen", "haz clic para usar este tema en todas las pantallas", "点击在所有屏幕上使用此主题"],
    "＋ Criar tema a partir do atual": ["＋ Create theme from the current one", "＋ Crear tema a partir del actual", "＋ 基于当前主题创建"],
    "Modo": ["Mode", "Modo", "模式"],
    "Desligado": ["Off", "Apagado", "关闭"],
    "a tela continua no layout normal": ["the screen stays on the normal layout", "la pantalla sigue en el diseño normal", "屏幕保持普通布局"],
    "não troca de layout nesse momento": ["doesn't switch layout at this moment", "no cambia de diseño en este momento", "此时不切换布局"],
    "Nenhum layout desse modo ainda. Em \"☰ Todos os layouts\" dá pra mover um layout pra cá.": ["No layout for this mode yet. In \"☰ All layouts\" you can move a layout here.", "Aún no hay diseños de este modo. En \"☰ Todos los diseños\" puedes mover uno aquí.", "此模式还没有布局。可在“☰ 全部布局”中把布局移到这里。"],
    "Em \"Todos os layouts\" dá pra renomear, duplicar, excluir, importar/exportar e mover layouts entre os modos.": ["In \"All layouts\" you can rename, duplicate, delete, import/export and move layouts between modes.", "En \"Todos los diseños\" puedes renombrar, duplicar, eliminar, importar/exportar y mover diseños entre modos.", "在“全部布局”中可以重命名、复制、删除、导入/导出以及在模式之间移动布局。"],
    "Voltar pra lista de layouts": ["Back to the layout list", "Volver a la lista de diseños", "返回布局列表"],
    "Layout de cada tela": ["Layout for each screen", "Diseño de cada pantalla", "每个屏幕的布局"],
    "← Voltar": ["← Back", "← Volver", "← 返回"],
    "Ver os temas na tela": ["Show themes on screen", "Ver los temas en la pantalla", "在此屏幕上查看主题"],
    "O que aparece na USB Screen":["What shows on the USB Screen", "Qué se muestra en la USB Screen", "USB Screen 上显示的内容"],
    "Tela normal": ["Normal screen", "Pantalla normal", "普通屏幕"],
    "Jogando": ["Gaming", "Jugando", "游戏中"],
    "Ouvindo música": ["Playing music", "Escuchando música", "播放音乐"],
    "Clique num layout pra usar nesse modo. Prioridade quando mais de um acontece: jogo > música > tela normal. As cores vêm da aba Tema.": ["Click a layout to use it in this mode. Priority when more than one happens: game > music > normal screen. Colors come from the Theme tab.", "Haz clic en un diseño para usarlo en este modo. Prioridad cuando ocurre más de uno: juego > música > pantalla normal. Los colores vienen de la pestaña Tema.", "点击布局即可在此模式中使用。同时发生时的优先级：游戏 > 音乐 > 普通屏幕。颜色来自 主题 标签页。"],
    "O mesmo tema vale pra todas as telas. Clique num tema pra usar: todas as telas mudam juntas.": ["The same theme applies to every screen. Click a theme to use it: all screens change together.", "El mismo tema vale para todas las pantallas. Haz clic en un tema para usarlo: todas las pantallas cambian juntas.", "同一主题适用于所有屏幕。点击主题即可使用：所有屏幕一起变化。"],
    "quando nada abaixo está acontecendo": ["when none of the others is happening", "cuando no pasa nada de lo demás", "其他场景都未发生时"],
    "jogo detectado (FPS do RTSS)": ["game detected (RTSS FPS)", "juego detectado (FPS de RTSS)", "检测到游戏（RTSS FPS）"],
    "música ou vídeo tocando no Windows": ["music or video playing in Windows", "música o video sonando en Windows", "Windows 正在播放音乐或视频"],
    "desligado: a tela continua no layout normal": ["off: the screen stays on the normal layout", "apagado: la pantalla sigue en el diseño normal", "关闭：屏幕保持普通布局"],
    "nenhum": ["none", "ninguno", "无"],
    "aparece quando um jogo é detectado (FPS do RTSS)": ["shows when a game is detected (RTSS FPS)", "aparece cuando se detecta un juego (FPS de RTSS)", "检测到游戏时显示（RTSS FPS）"],
    "aparece quando uma música ou vídeo está tocando no Windows": ["shows when music or video is playing in Windows", "aparece cuando suena música o video en Windows", "Windows 正在播放音乐或视频时显示"],
    "padrão: aparece quando nenhum outro modo está ativo": ["default: shows when no other mode is active", "predeterminado: aparece cuando ningún otro modo está activo", "默认：没有其他模式启用时显示"],
    "troca sozinho quando um jogo abre": ["switches automatically when a game opens", "cambia solo cuando se abre un juego", "游戏打开时自动切换"],
    "troca sozinho quando uma música ou vídeo toca": ["switches automatically when music or video plays", "cambia solo cuando suena música o video", "播放音乐或视频时自动切换"],
    "✎ Editar layout": ["✎ Edit layout", "✎ Editar diseño", "✎ 编辑布局"],
    "✎ Editar": ["✎ Edit", "✎ Editar", "✎ 编辑"],
    "☰ Todos os layouts": ["☰ All layouts", "☰ Todos los diseños", "☰ 全部布局"],
    "＋ Novo layout": ["＋ New layout", "＋ Nuevo diseño", "＋ 新建布局"],
    "🔒 = cores fixas (não muda com o tema). Em \"Todos os layouts\" dá pra renomear, duplicar, importar/exportar e mover layouts entre os momentos.": ["🔒 = fixed colors (doesn't change with the theme). In \"All layouts\" you can rename, duplicate, import/export and move layouts between moments.", "🔒 = colores fijos (no cambia con el tema). En \"Todos los diseños\" puedes renombrar, duplicar, importar/exportar y mover diseños entre momentos.", "🔒 = 固定颜色（不随主题变化）。在“全部布局”中可以重命名、复制、导入/导出以及在场景之间移动布局。"],
    "segue o tema": ["follows the theme", "sigue el tema", "跟随主题"],
    "cores fixas": ["fixed colors", "colores fijos", "固定颜色"],
    "muda de cor quando você troca o tema": ["changes color when you switch the theme", "cambia de color cuando cambias el tema", "切换主题时颜色随之变化"],
    "não muda com o tema": ["doesn't change with the theme", "no cambia con el tema", "不随主题变化"],
    "Nome do novo layout (cópia do layout da tela normal):": ["Name of the new layout (copy of the normal screen layout):", "Nombre del nuevo diseño (copia del diseño de la pantalla normal):", "新布局名称（复制普通屏幕的布局）："],
    "Tema de cores": ["Color theme", "Tema de colores", "配色主题"],
    "Temas prontos": ["Built-in themes", "Temas incluidos", "内置主题"],
    "Meus temas": ["My themes", "Mis temas", "我的主题"],
    "clique pra usar este tema": ["click to use this theme", "haz clic para usar este tema", "点击使用此主题"],
    "Quer cores suas? Use \"Duplicar\" num tema e mude as 7 cores.": ["Want your own colors? \"Duplicate\" a theme and change the 7 colors.", "¿Quieres tus colores? Usa \"Duplicar\" en un tema y cambia los 7 colores.", "想要自己的颜色？在主题上点“复制”，然后修改 7 种颜色。"],
    "Converter pra seguir o tema": ["Convert to follow the theme", "Convertir para seguir el tema", "转换为跟随主题"],
    "Converter troca as cores que batem com um tema pelas cores do tema (cores de alerta e de estado ficam fixas) e guarda uma cópia em config/backup-temas.": ["Converting replaces colors that match a theme with theme colors (alert and state colors stay fixed) and keeps a copy in config/backup-temas.", "Convertir cambia los colores que coinciden con un tema por colores del tema (los de alerta y estado quedan fijos) y guarda una copia en config/backup-temas.", "转换会把与主题匹配的颜色替换为主题颜色（警报和状态颜色保持固定），并在 config/backup-temas 中保留副本。"],
    "Do tema": ["From theme", "Del tema", "主题色"],
    "Fixa": ["Fixed", "Fijo", "固定"],
    "a cor muda junto quando você troca o tema": ["the color changes when you switch the theme", "el color cambia cuando cambias el tema", "切换主题时颜色随之变化"],
    "cor que não muda com o tema": ["color that doesn't change with the theme", "color que no cambia con el tema", "不随主题变化的颜色"],
    "Nenhum widget selecionado: estas são as opções do layout. Clique num widget pra ver as dele.": ["No widget selected: these are the layout options. Click a widget to see its own.", "Ningún widget seleccionado: estas son las opciones del diseño. Haz clic en un widget para ver las suyas.", "未选择组件：这些是布局选项。点击组件可查看其选项。"],
    "Avançado: tema só deste layout": ["Advanced: theme just for this layout", "Avanzado: tema solo para este diseño", "高级：仅此布局的主题"],
    "Cores": ["Colors", "Colores", "颜色"],
    "\"Seguir o tema geral\" = muda junto com a aba Tema. Escolhendo um tema aqui, este layout fica sempre com ele.": ["\"Follow the general theme\" = changes with the Theme tab. Picking a theme here keeps this layout always on it.", "\"Seguir el tema general\" = cambia con la pestaña Tema. Eligiendo un tema aquí, este diseño queda siempre con él.", "“跟随通用主题” = 随 主题 标签页变化。在此选择主题后，此布局将始终使用它。"],
    // temas de cor
    "Temas": ["Themes", "Temas", "主题"],
    "Tema de cores (vale pra todos os layouts que usam cores do tema)": ["Color theme (applies to every layout that uses theme colors)", "Tema de colores (vale para todos los diseños que usan colores del tema)", "配色主题（适用于所有使用主题颜色的布局）"],
    "Tema": ["Theme", "Tema", "主题"],
    "do tema": ["from theme", "del tema", "使用主题"],
    "o fundo usa a cor Fundo do tema (muda junto quando troca o tema)": ["the background uses the theme's Background color (changes with the theme)", "el fondo usa el color Fondo del tema (cambia con el tema)", "背景使用主题的背景色（随主题变化）"],
    "Cores do tema deste layout: seguir o tema global (troca junto com todos) ou fixar um tema só pra ele": ["Theme colors for this layout: follow the global theme (changes with all) or pin a theme just for it", "Colores del tema de este diseño: seguir el tema global (cambia con todos) o fijar un tema solo para él", "此布局的主题颜色：跟随全局主题（一起变化）或单独固定一个主题"],
    "Temas de cor": ["Color themes", "Temas de color", "配色主题"],
    "✓ ativo": ["✓ active", "✓ activo", "✓ 使用中"],
    "meu tema": ["my theme", "mi tema", "我的主题"],
    "Usar": ["Use", "Usar", "使用"],
    "cria uma cópia que dá pra editar": ["creates an editable copy", "crea una copia editable", "创建可编辑的副本"],
    "Troca as cores fixas que batem com um tema pelas cores do tema, pra ele mudar junto quando trocar o tema. Cores que não batem (alertas, estados, efeitos) continuam fixas. Faz backup antes.": ["Replaces fixed colors that match a theme with theme colors, so the layout changes along with the theme. Colors that don't match (alerts, states, effects) stay fixed. Makes a backup first.", "Cambia los colores fijos que coinciden con un tema por colores del tema, para que el diseño cambie con el tema. Los que no coinciden (alertas, estados, efectos) quedan fijos. Hace copia de seguridad antes.", "将与主题匹配的固定颜色替换为主题颜色，使布局随主题变化。不匹配的颜色（警报、状态、效果）保持固定。会先备份。"],
    "Converter pra cores do tema": ["Convert to theme colors", "Convertir a colores del tema", "转换为主题颜色"],
    "Editar tema": ["Edit theme", "Editar tema", "编辑主题"],
    "Novo tema": ["New theme", "Nuevo tema", "新主题"],
    "Prévia com o layout aberto (só muda o que usa cor do tema):": ["Preview with the open layout (only what uses theme colors changes):", "Vista previa con el diseño abierto (solo cambia lo que usa colores del tema):", "使用当前布局预览（只有使用主题颜色的部分会变化）："],
    "Salvar tema": ["Save theme", "Guardar tema", "保存主题"],
    "Nome do novo tema:": ["Name of the new theme:", "Nombre del nuevo tema:", "新主题名称："],
    "Dê um nome pro tema": ["Give the theme a name", "Ponle un nombre al tema", "请为主题命名"],
    "Card": ["Card", "Tarjeta", "卡片"],
    "Destaque": ["Accent", "Destacado", "强调色"],
    "Texto": ["Text", "Texto", "文字"],
    "Texto secundário": ["Secondary text", "Texto secundario", "次要文字"],
    "Trilho": ["Track", "Pista", "轨道"],
    "Destaque 2": ["Accent 2", "Destacado 2", "强调色 2"],
    "cor fixa (ou @accent, @text... pra usar uma cor do tema)": ["fixed color (or @accent, @text... to use a theme color)", "color fijo (o @accent, @text... para usar un color del tema)", "固定颜色（或用 @accent、@text… 使用主题颜色）"],
    "Layout de modo: mostra na tela por alguns segundos pra conferir e volta sozinho (o padrão não muda)": ["Mode layout: shows it on the screen for a few seconds so you can check it, then switches back (the default doesn't change)", "Diseño de modo: se muestra en pantalla unos segundos para revisarlo y vuelve solo (el predeterminado no cambia)", "模式布局：在屏幕上显示几秒供检查，之后自动恢复（默认布局不变）"],
    "Renomear": ["Rename", "Renombrar", "重命名"],
    "Mostrar na pasta": ["Show in folder", "Mostrar en carpeta", "在文件夹中显示"],
    "Pasta dos layouts:": ["Layouts folder:", "Carpeta de diseños:", "布局文件夹："],
    "Abrir pasta": ["Open folder", "Abrir carpeta", "打开文件夹"],
    "Paletas e alertas ficam em": ["Palettes and alerts are stored in", "Paletas y alertas están en", "调色板和警报保存在"],
    "● na tela": ["● on screen", "● en pantalla", "● 屏幕上"],
    "ao jogar": ["while gaming", "al jugar", "游戏时"],
    "Modo jogo": ["Game mode", "Modo juego", "游戏模式"],
    "Padrão": ["Default", "Predeterminado", "默认"],
    "Jogo": ["Game", "Juego", "游戏"],
    "sem layout de jogo": ["no game layout", "sin diseño de juego", "无游戏布局"],
    "Sem layout de jogo": ["No game layout", "Sin diseño de juego", "无游戏布局"],
    "A USB Screen fica sempre no layout padrão, mesmo jogando.": ["The USB Screen always stays on the default layout, even while gaming.", "La USB Screen se queda siempre en el diseño predeterminado, incluso jugando.", "即使在游戏中，USB Screen 也始终保持默认布局。"],
    "✓ selecionado": ["✓ selected", "✓ seleccionado", "✓ 已选择"],
    "✓ Usando ao jogar": ["✓ Used while gaming", "✓ En uso al jugar", "✓ 游戏时使用中"],
    "Usar ao jogar": ["Use while gaming", "Usar al jugar", "游戏时使用"],
    "Mover pra Padrão": ["Move to Default", "Mover a Predeterminado", "移到默认"],
    "Nenhum layout padrão.": ["No default layouts.", "No hay diseños predeterminados.", "没有默认布局。"],
    "Nenhum layout de jogo ainda. Na aba Padrão, use \"Mover pra jogo\".": ["No game layouts yet. In the Default tab, use \"Move to game\".", "Aún no hay diseños de juego. En la pestaña Predeterminado, usa \"Mover a juego\".", "还没有游戏布局。请在“默认”标签页中使用“移到游戏”。"],
    "Mover pra jogo": ["Move to game", "Mover a juego", "移到游戏"],
    "sem layout de música": ["no music layout", "sin diseño de música", "无音乐布局"],
    "Sem layout de música": ["No music layout", "Sin diseño de música", "无音乐布局"],
    "ao ouvir música": ["while playing music", "al escuchar música", "播放音乐时"],
    "✓ Usando ao ouvir música": ["✓ Used while playing music", "✓ En uso al escuchar música", "✓ 播放音乐时使用中"],
    "Usar ao ouvir música": ["Use while playing music", "Usar al escuchar música", "播放音乐时使用"],
    "Mover pra música": ["Move to music", "Mover a música", "移到音乐"],
    "Troca sozinho quando uma música ou vídeo começa a tocar no Windows e volta uns segundos depois de pausar. Jogando, o layout de jogo tem prioridade.": ["Switches automatically when music or a video starts playing in Windows, and switches back a few seconds after you pause. While gaming, the game layout wins.", "Cambia solo cuando empieza a sonar música o un video en Windows y vuelve unos segundos después de pausar. Jugando, el diseño de juego tiene prioridad.", "Windows 开始播放音乐或视频时自动切换，暂停几秒后恢复。游戏时以游戏布局优先。"],
    "Só entrar quando tiver artista (ou o canal, no YouTube)": ["Only switch when there is an artist (or the channel, on YouTube)", "Solo cambiar cuando haya artista (o el canal, en YouTube)", "仅在有艺术家（或 YouTube 频道名）时切换"],
    "Áudio sem artista (ex.: Instagram no navegador) continua só no card do layout padrão.": ["Audio without an artist (e.g. Instagram in the browser) stays only in the default layout's card.", "El audio sin artista (p. ej. Instagram en el navegador) sigue solo en la tarjeta del diseño predeterminado.", "没有艺术家信息的音频（如浏览器中的 Instagram）只显示在默认布局的卡片中。"],
    "A USB Screen fica no layout padrão quando algo toca (o card de música dele continua funcionando).": ["The USB Screen stays on the default layout when something plays (its music card still works).", "La USB Screen se queda en el diseño predeterminado cuando algo suena (su tarjeta de música sigue funcionando).", "播放时 USB Screen 保持默认布局（其中的音乐卡片照常工作）。"],
    "Nenhum layout de música ainda. Na aba Padrão, use \"Mover pra música\".": ["No music layouts yet. In the Default tab, use \"Move to music\".", "Aún no hay diseños de música. En la pestaña Predeterminado, usa \"Mover a música\".", "还没有音乐布局。请在“默认”标签页中使用“移到音乐”。"],
    "Equalizador": ["Equalizer", "Ecualizador", "均衡器"],
    "automático (vídeo inteiro com fundo desfocado)": ["automatic (whole video with blurred background)", "automático (video entero con fondo desenfocado)", "自动（完整视频 + 模糊背景）"],
    "inteira com fundo desfocado": ["whole, blurred background", "entera con fondo desenfocado", "完整 + 模糊背景"],
    "Barras": ["Bars", "Barras", "条数"],
    "Estilo": ["Style", "Estilo", "样式"],
    "barras": ["bars", "barras", "柱状"],
    "espelhado (do meio)": ["mirrored (from the middle)", "espejado (desde el centro)", "镜像（从中间）"],
    "Mostrar picos": ["Show peaks", "Mostrar picos", "显示峰值"],
    "Cor dos picos": ["Peak color", "Color de los picos", "峰值颜色"],
    "Fundo das barras": ["Bar background", "Fondo de las barras", "柱背景"],
    "Equalizador: barras pelo som que sai no PC (qualquer app). Só mede o volume de cada faixa; nada é gravado.": ["Equalizer: bars driven by the sound your PC plays (any app). It only measures the level of each band; nothing is recorded.", "Ecualizador: barras según el sonido que sale del PC (cualquier app). Solo mide el nivel de cada banda; no se graba nada.", "均衡器：根据电脑播放的声音（任何应用）显示柱状。只测量各频段的音量，不录制任何内容。"],
    "Mover pra layouts": ["Move to layouts", "Mover a diseños", "移到布局"],
    "Layout ao jogar:": ["Layout while gaming:", "Diseño al jugar:", "游戏时的布局："],
    "Nenhum layout normal.": ["No regular layouts.", "No hay diseños normales.", "没有普通布局。"],
    "Nenhum layout de jogo. Use \"Mover pra jogo\" num layout acima.": ["No game layouts. Use \"Move to game\" on a layout above.", "No hay diseños de juego. Usa \"Mover a juego\" en un diseño de arriba.", "没有游戏布局。请在上方的布局上使用“移到游戏”。"],
    "(desligado)": ["(off)", "(desactivado)", "（关闭）"],
    "Troca sozinho quando um jogo é detectado (FPS do RTSS) e volta ao fechar.": ["Switches automatically when a game is detected (RTSS FPS) and switches back when it closes.", "Cambia solo cuando se detecta un juego (FPS de RTSS) y vuelve al cerrarlo.", "检测到游戏（RTSS 帧率）时自动切换，关闭游戏后自动恢复。"],
    "(editando)": ["(editing)", "(editando)", "（编辑中）"],
    // navegador de arquivos
    "Ir": ["Go", "Ir", "前往"],
    "Clique numa imagem pra usar. Pastas abrem com um clique.": ["Click an image to use it. Folders open with one click.", "Haz clic en una imagen para usarla. Las carpetas se abren con un clic.", "点击图片即可使用。单击可打开文件夹。"],
    "Nenhuma pasta ou imagem aqui.": ["No folders or images here.", "No hay carpetas ni imágenes aquí.", "这里没有文件夹或图片。"],
    // pagina sem servidor / desligado
    "Editor desligado": ["Editor closed", "Editor cerrado", "编辑器已关闭"],
    "Editor sem servidor": ["Editor without server", "Editor sin servidor", "编辑器未连接服务器"],
    "A USB Screen continua rodando. Pra editar de novo, abra o atalho USB Screen.": ["The USB Screen keeps running. To edit again, open the USB Screen shortcut.", "La USB Screen sigue funcionando. Para editar de nuevo, abre el acceso directo USB Screen.", "USB Screen 仍在运行。要再次编辑，请打开 USB Screen 快捷方式。"],
    // dicas (title)
    "Ctrl+Z": ["Ctrl+Z", "Ctrl+Z", "Ctrl+Z"], "Ctrl+Y": ["Ctrl+Y", "Ctrl+Y", "Ctrl+Y"],
    "Encerra o servidor do editor (o dashboard continua)": ["Stops the editor server (the screen keeps running)", "Detiene el servidor del editor (la pantalla sigue funcionando)", "停止编辑器服务器（屏幕继续运行）"],
    "Renomear, duplicar, excluir, ver a pasta": ["Rename, duplicate, delete, show folder", "Renombrar, duplicar, eliminar, ver carpeta", "重命名、复制、删除、查看文件夹"],
    "apagar esta paleta": ["delete this palette", "eliminar esta paleta", "删除此调色板"],
    "centralizar na horizontal": ["center horizontally", "centrar horizontalmente", "水平居中"],
    "centralizar na vertical": ["center vertically", "centrar verticalmente", "垂直居中"],
    "copiar o caminho": ["copy path", "copiar ruta", "复制路径"],
    "encostar embaixo": ["align bottom", "alinear abajo", "贴齐底部"],
    "encostar na direita": ["align right", "alinear a la derecha", "贴齐右侧"],
    "encostar na esquerda": ["align left", "alinear a la izquierda", "贴齐左侧"],
    "encostar no topo": ["align top", "alinear arriba", "贴齐顶部"],
    "esquerda: nova | direita: original (clique pra voltar)": ["left: new | right: original (click to revert)", "izquierda: nueva | derecha: original (clic para volver)", "左：新颜色 | 右：原颜色（点击还原）"],
    "gruda na grade e nas bordas/centros dos outros widgets (Ctrl durante o arrasto desliga)": ["snaps to the grid and to other widgets' edges/centers (hold Ctrl while dragging to disable)", "se ajusta a la cuadrícula y a bordes/centros de otros widgets (Ctrl al arrastrar lo desactiva)", "吸附到网格及其他组件的边缘/中心（拖动时按住 Ctrl 可关闭）"],
    "mostra a grade no canvas": ["shows the grid on the canvas", "muestra la cuadrícula en el lienzo", "在画布上显示网格"],
    "mostra o contorno de todos os componentes, mesmo sem selecionar": ["shows every widget's outline, even when not selected", "muestra el contorno de todos los widgets, aunque no estén seleccionados", "显示所有组件的轮廓（即使未选中）"],
    "remover da paleta": ["remove from palette", "quitar de la paleta", "从调色板移除"],
    "salva as cores em uso como uma paleta com nome": ["saves the colors in use as a named palette", "guarda los colores en uso como una paleta con nombre", "将当前使用的颜色保存为命名调色板"],
    "rrggbb": ["rrggbb", "rrggbb", "rrggbb"],
    // mensagens de status / caixas
    "desfeito": ["undone", "deshecho", "已撤销"],
    "refeito": ["redone", "rehecho", "已重做"],
    "recortado": ["cut", "cortado", "已剪切"],
    "nada copiado": ["nothing copied", "nada copiado", "未复制任何内容"],
    "este widget não tem cor": ["this widget has no color", "este widget no tiene color", "此组件没有颜色"],
    "selecione um widget e um campo de cor": ["select a widget and a color field", "selecciona un widget y un campo de color", "请选择组件和颜色字段"],
    "alertas salvos (valem pra todos os layouts)": ["alerts saved (apply to every layout)", "alertas guardadas (valen para todos los diseños)", "警报已保存（适用于所有布局）"],
    "Desligar o servidor do editor? A USB Screen continua rodando.": ["Close the editor server? The USB Screen keeps running.", "¿Cerrar el servidor del editor? La USB Screen sigue funcionando.", "关闭编辑器服务器？USB Screen 将继续运行。"],
    "Nome da cópia:": ["Copy name:", "Nombre de la copia:", "副本名称："],
    "Nome da paleta:": ["Palette name:", "Nombre de la paleta:", "调色板名称："],
    "Nome do novo layout (copia o atual):": ["New layout name (copies the current one):", "Nombre del nuevo diseño (copia el actual):", "新布局名称（复制当前布局）："],
    "erro": ["error", "error", "错误"],
    // erros do servidor
    "layout nao existe": ["layout does not exist", "el diseño no existe", "布局不存在"],
    "nao da pra excluir o unico layout": ["the only layout can't be deleted", "no se puede eliminar el único diseño", "无法删除唯一的布局"],
    "nome vazio ou ja existe": ["name is empty or already exists", "nombre vacío o ya existe", "名称为空或已存在"],
  };

  // textos montados com valores (regex no texto em portugues -> funcao(lingua, match))
  const L = (lang, pt, en, es, zh) => ({pt, en, es, zh})[lang];
  const R = [
    [/^\+(\d) dias$/, (g, m) => L(g, "", `+${m[1]} days`, `+${m[1]} días`, `+${m[1]} 天`)],
    [/^Clima \+(\d) dia: (nome|máxima|mínima|chuva|condição)$/, (g, m) => {
      const f = {nome: ["day name", "nombre del día", "星期"], "máxima": ["high", "máxima", "最高"], "mínima": ["low", "mínima", "最低"], chuva: ["rain", "lluvia", "降雨"], "condição": ["condition", "condición", "天气状况"]}[m[2]];
      return L(g, "", `Weather +${m[1]} day: ${f[0]}`, `Clima +${m[1]} día: ${f[1]}`, `天气 +${m[1]} 天：${f[2]}`); }],
    [/^layout importado: (.+)$/, (g, m) => L(g, "", `layout imported: ${m[1]}`, `diseño importado: ${m[1]}`, `已导入布局：${m[1]}`)],
    [/^Este layout tem alterações que não foram salvas \((.+)\)\.$/, (g, m) => L(g, "", `This layout has unsaved changes (${m[1]}).`, `Este diseño tiene cambios sin guardar (${m[1]}).`, `此布局有未保存的更改（${m[1]}）。`)],
    [/^alterações recuperadas: clique em Salvar pra gravar$/, (g, m) => L(g, "", "changes recovered: click Save to keep them", "cambios recuperados: haz clic en Guardar", "已恢复更改：点击保存以写入")],
    [/^Erro ao salvar(: (.+))?$/, (g, m) => L(g, "", "Error saving" + (m[1] || ""), "Error al guardar" + (m[1] || ""), "保存出错" + (m[1] || ""))],
    [/^exportado: (.+)$/, (g, m) => L(g, "", `exported: ${m[1]}`, `exportado: ${m[1]}`, `已导出：${m[1]}`)],
    [/^Mídia: (.+)$/, (g, m) => { const f = D[m[1]]; return f ? L(g, "", `Media: ${f[0]}`, `Multimedia: ${f[1]}`, `媒体：${f[2]}`) : ""; }],
    [/^Clima: (.+)$/, (g, m) => { const f = D[m[1]]; return f ? L(g, "", `Weather: ${f[0]}`, `Clima: ${f[1]}`, `天气：${f[2]}`) : ""; }],
    [/^cidade do clima: (.+)$/, (g, m) => L(g, "", `weather city: ${m[1]}`, `ciudad del clima: ${m[1]}`, `天气城市：${m[1]}`)],
    [/^sem conexao com a Open-Meteo: (.+)$/, (g, m) => L(g, "", `no connection to Open-Meteo: ${m[1]}`, `sin conexión con Open-Meteo: ${m[1]}`, `无法连接 Open-Meteo：${m[1]}`)],
    [/^na tela: (.+)$/, (g, m) => L(g, "", `on screen: ${m[1]}`, `en pantalla: ${m[1]}`, `屏幕上：${m[1]}`)],
    [/^ao jogar: (.+)$/, (g, m) => L(g, "", `while gaming: ${m[1]}`, `al jugar: ${m[1]}`, `游戏时：${m[1]}`)],
    [/^ao ouvir: (.+)$/, (g, m) => L(g, "", `while playing: ${m[1]}`, `al escuchar: ${m[1]}`, `播放时：${m[1]}`)],
    [/^Tema atual: (.+)$/, (g, m) => L(g, "", `Current theme: ${m[1]}`, `Tema actual: ${m[1]}`, `当前主题：${m[1]}`)],
    [/^seguir o tema geral \((.+)\)$/, (g, m) => L(g, "", `follow the general theme (${m[1]})`, `seguir el tema general (${m[1]})`, `跟随通用主题（${m[1]}）`)],
    [/^(\d+) layouts, não mudam com o tema$/, (g, m) => L(g, "", `${m[1]} layouts, don't change with the theme`, `${m[1]} diseños, no cambian con el tema`, `${m[1]} 个布局，不随主题变化`)],
    [/^Tema \((.+)\)$/, (g, m) => `${L(g, "Tema", "Theme", "Tema", "主题")} (${m[1]})`],
    [/^global \((.+)\)$/, (g, m) => `${L(g, "global", "global", "global", "全局")} (${m[1]})`],
    [/^Layout aberto \('(.+)'\)$/, (g, m) => L(g, "", `Open layout ('${m[1]}')`, `Diseño abierto ('${m[1]}')`, `当前布局（'${m[1]}'）`)],
    [/^tema '(.+)' ativo em todos os layouts que seguem o tema$/, (g, m) => L(g, "", `theme '${m[1]}' active on every layout that follows the theme`, `tema '${m[1]}' activo en todos los diseños que siguen el tema`, `主题 '${m[1]}' 已应用于所有跟随主题的布局`)],
    [/^tema '(.+)' salvo$/, (g, m) => L(g, "", `theme '${m[1]}' saved`, `tema '${m[1]}' guardado`, `主题 '${m[1]}' 已保存`)],
    [/^cor do tema: (.+) \(escolher uma cor fixa desliga do tema\)$/, (g, m) => L(g, "", `theme color: ${tr(m[1], g)} (picking a fixed color unlinks it)`, `color del tema: ${tr(m[1], g)} (elegir un color fijo lo desvincula)`, `主题颜色：${tr(m[1], g)}（选择固定颜色会解除关联）`)],
    [/^versão (.+)$/, (g, m) => `${L(g, "versão", "version", "versión", "版本")} ${m[1]}`],
    [/^Versão (.+) disponível$/, (g, m) => L(g, "", `Version ${m[1]} available`, `Versión ${m[1]} disponible`, `${m[1]} 版本可用`)],
    [/^(.+) \(na tela\)$/, (g, m) => `${m[1]} (${L(g, "na tela", "on screen", "en pantalla", "屏幕上")})`],
    [/^(\d+) widgets · (.+)$/, (g, m) => `${m[1]} ${L(g, "widgets", "widgets", "widgets", "个组件")} · ${m[2]}`],
    [/^(.+) · (.+)$/, (g, m) => `${tr(m[1], g)} · ${m[2]}`],
    [/^(.+):$/, (g, m) => D[m[1]] ? tr(m[1], g) + (g === "zh" ? "：" : ":") : null],
    [/^([0-9a-f]{6}) \(botão direito ou × remove\)$/, (g, m) => `${m[1]} (${L(g, "", "right-click or × removes", "clic derecho o × quita", "右键或 × 删除")})`],
    [/^copiar (.*)$/, (g, m) => `${L(g, "", "copy", "copiar", "复制")} ${m[1]}`],
    [/^(\d+) widgets selecionados: movem, duplicam e apagam juntos\. Os valores mostrados são do principal \((.+)\); ao mudar uma propriedade \(exceto posição e tamanho\), ela muda em todos os selecionados que a têm\.$/,
      (g, m) => L(g, "", `${m[1]} widgets selected: they move, duplicate and delete together. Values shown are from the main one (${tr(m[2], g)}); changing a property (except position and size) changes it on every selected widget that has it.`,
        `${m[1]} widgets seleccionados: se mueven, duplican y eliminan juntos. Los valores mostrados son del principal (${tr(m[2], g)}); al cambiar una propiedad (excepto posición y tamaño), cambia en todos los seleccionados que la tengan.`,
        `已选择 ${m[1]} 个组件：将一起移动、复制和删除。显示的是主组件（${tr(m[2], g)}）的值；修改属性（位置和大小除外）会应用到所有具有该属性的已选组件。`)],
    [/^Limite do GIF: (\d+)x(\d+), área (\d+) px\. Com (\d+)x(\d+) ≈ ([\d.]+) fps no pior caso \(display aceita só 250 KB\/s\)\.$/,
      (g, m) => L(g, "", `GIF limit: ${m[1]}x${m[2]}, area ${m[3]} px. At ${m[4]}x${m[5]} ≈ ${m[6]} fps worst case (the display accepts only 250 KB/s).`,
        `Límite del GIF: ${m[1]}x${m[2]}, área ${m[3]} px. Con ${m[4]}x${m[5]} ≈ ${m[6]} fps en el peor caso (la pantalla acepta solo 250 KB/s).`,
        `GIF 限制：${m[1]}x${m[2]}，面积 ${m[3]} 像素。${m[4]}x${m[5]} 时最差约 ${m[6]} fps（屏幕仅支持 250 KB/s）。`)],
    [/^layout '(.+)' carregado$/, (g, m) => L(g, "", `layout '${m[1]}' loaded`, `diseño '${m[1]}' cargado`, `已加载布局“${m[1]}”`)],
    [/^'(.+)' aplicado na tela e aberto pra edição$/, (g, m) => L(g, "", `'${m[1]}' applied to the screen and opened for editing`, `'${m[1]}' aplicado a la pantalla y abierto para editar`, `“${m[1]}”已应用到屏幕并打开编辑`)],
    [/^aplicado na tela (.+)$/, (g, m) => L(g, "", `applied to screen ${m[1]}`, `aplicado a la pantalla ${m[1]}`, `已应用到屏幕 ${m[1]}`)],
    [/^'(.+)' é layout de ([^:]+): mostrando na tela por (\d+) s pra conferir, depois volta sozinho$/, (g, m) => {
      const md = {"jogo": ["game", "juego", "游戏"], "música": ["music", "música", "音乐"],
      }[m[2]] || [m[2], m[2], m[2]];
      return L(g, "", `'${m[1]}' is a ${md[0]} layout: showing it on the screen for ${m[3]} s so you can check it, then it switches back`,
        `'${m[1]}' es un diseño de ${md[1]}: se muestra en pantalla ${m[3]} s para revisarlo y luego vuelve solo`,
        `“${m[1]}”是${md[2]}布局：在屏幕上显示 ${m[3]} 秒供检查，之后自动恢复`);
    }],
    [/^salvo (.+)$/, (g, m) => L(g, "", `saved ${m[1]}`, `guardado ${m[1]}`, `已保存 ${m[1]}`)],
    [/^copiado (.+)$/, (g, m) => L(g, "", `copied ${m[1]}`, `copiado ${m[1]}`, `已复制 ${m[1]}`)],
    [/^cor (.+) removida$/, (g, m) => L(g, "", `color ${m[1]} removed`, `color ${m[1]} quitado`, `已移除颜色 ${m[1]}`)],
    [/^(\d+) widget\(s\) copiado\(s\)$/, (g, m) => L(g, "", `${m[1]} widget(s) copied`, `${m[1]} widget(s) copiado(s)`, `已复制 ${m[1]} 个组件`)],
    [/^(\d+) widget\(s\) colado\(s\)$/, (g, m) => L(g, "", `${m[1]} widget(s) pasted`, `${m[1]} widget(s) pegado(s)`, `已粘贴 ${m[1]} 个组件`)],
    [/^Excluir '(.+)'\?$/, (g, m) => L(g, "", `Delete '${m[1]}'?`, `¿Eliminar '${m[1]}'?`, `删除“${m[1]}”？`)],
    [/^Excluir o layout '(.+)'\? Não dá pra desfazer\.$/, (g, m) => L(g, "", `Delete layout '${m[1]}'? This can't be undone.`, `¿Eliminar el diseño '${m[1]}'? No se puede deshacer.`, `删除布局“${m[1]}”？此操作无法撤销。`)],
    [/^Novo nome pra '(.+)':$/, (g, m) => L(g, "", `New name for '${m[1]}':`, `Nuevo nombre para '${m[1]}':`, `“${m[1]}”的新名称：`)],
    [/^Apagar a paleta '(.+)'\?$/, (g, m) => L(g, "", `Delete palette '${m[1]}'?`, `¿Eliminar la paleta '${m[1]}'?`, `删除调色板“${m[1]}”？`)],
    [/^A paleta '(.+)' ficou vazia\. Apagar a paleta\?$/, (g, m) => L(g, "", `Palette '${m[1]}' is now empty. Delete it?`, `La paleta '${m[1]}' quedó vacía. ¿Eliminarla?`, `调色板“${m[1]}”已空。要删除吗？`)],
    [/^ja existe um layout chamado '(.+)'$/, (g, m) => L(g, "", `a layout named '${m[1]}' already exists`, `ya existe un diseño llamado '${m[1]}'`, `已存在名为“${m[1]}”的布局`)],
  ];

  // blocos com formatacao (data-i18n-html="chave")
  const HTML = {
    help_canvas: {
      en: 'Hover the preview to see each widget; click to select, drag to move, orange corner to resize. <b>Ctrl+click</b> or <b>drag on the background</b> to select several (they move, duplicate and delete together). Arrow keys move 1 px (Shift = 10). Delete removes.',
      es: 'Pasa el ratón sobre la vista previa para ver cada widget; clic para seleccionar, arrastra para mover, esquina naranja para cambiar el tamaño. <b>Ctrl+clic</b> o <b>arrastrar en el fondo</b> para seleccionar varios (se mueven, duplican y eliminan juntos). Las flechas mueven 1 px (Shift = 10). Supr elimina.',
      zh: '将鼠标移到预览上可查看各组件；单击选择，拖动移动，拖动橙色角调整大小。<b>Ctrl+单击</b>或<b>在背景上拖动</b>可多选（一起移动、复制和删除）。方向键移动 1 像素（Shift = 10）。Delete 键删除。'},
    help_sources: {
      en: 'Game FPS, temperatures, VRAM etc. are not widgets: they are <b>data sources</b>. Add a Text / value (or Arc, Ring, Graph) and pick the source, e.g. "FPS (RTSS)".',
      es: 'El FPS del juego, las temperaturas, la VRAM, etc. no son widgets: son <b>fuentes de datos</b>. Añade un Texto / valor (o Arco, Círculo, Gráfico) y elige la fuente, p. ej. "FPS (RTSS)".',
      zh: '游戏帧率、温度、显存等不是组件，而是<b>数据源</b>。添加“文本 / 数值”（或弧形、圆环、图表）并选择数据源，例如“帧率 (RTSS)”。'},
  };

  let LANG = "pt";
  try { LANG = localStorage.getItem("usbscreen_lang") || "pt"; } catch (e) {}
  const IDX = {en: 0, es: 1, zh: 2};

  function tr(text, g) {
    g = g || LANG;
    if (g === "pt" || text == null) return text;
    const t = String(text), trim = t.trim();
    if (!trim) return t;
    const lead = t.slice(0, t.indexOf(trim)), tail = t.slice(t.indexOf(trim) + trim.length);
    if (D[trim]) return lead + D[trim][IDX[g]] + tail;
    for (const [re, fn] of R) {
      const m = trim.match(re);
      if (m) { const out = fn(g, m); if (out) return lead + out + tail; }
    }
    return t;
  }

  const done = new WeakMap();  // no -> ultimo texto ja traduzido (evita retraduzir em loop)
  function translateNode(n) {
    if (LANG === "pt") return;
    if (n.nodeType === 3) {
      if (n.parentNode && /^(SCRIPT|STYLE|TEXTAREA)$/.test(n.parentNode.nodeName)) return;
      if (done.get(n) === n.nodeValue) return;
      const out = tr(n.nodeValue);
      if (out !== n.nodeValue) n.nodeValue = out;
      done.set(n, n.nodeValue);
      return;
    }
    if (n.nodeType !== 1) return;
    if (n.dataset && n.dataset.i18nHtml && HTML[n.dataset.i18nHtml] && HTML[n.dataset.i18nHtml][LANG] && n.dataset.i18nDone !== LANG) {
      n.innerHTML = HTML[n.dataset.i18nHtml][LANG]; n.dataset.i18nDone = LANG; return;
    }
    for (const a of ["title", "placeholder", "label"]) {
      const v = n.getAttribute && n.getAttribute(a);
      if (v) { const o = tr(v); if (o !== v) n.setAttribute(a, o); }
    }
    for (const c of n.childNodes) translateNode(c);
  }

  function start() {
    // seletor de idioma no topo
    const hdr = document.querySelector("header");
    if (hdr && !document.getElementById("langSel")) {
      const lab = document.createElement("label");
      // simbolo de traducao branco (Lucide, ISC) dentro do proprio seletor, no padrao dos botoes do topo
      lab.style.cssText = "position:relative;display:inline-flex;align-items:center";
      lab.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="position:absolute;left:9px;pointer-events:none"><path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/></svg><select id="langSel" style="padding-left:30px">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}" ${k === LANG ? "selected" : ""}>${v}</option>`).join("")}</select>`;
      lab.title = "Idioma / Language";
      const anchor = document.getElementById("status");
      hdr.insertBefore(lab, anchor ? anchor.nextSibling : null);
      lab.querySelector("select").onchange = async e => {
        const g = e.target.value;
        try { localStorage.setItem("usbscreen_lang", g); } catch (x) {}
        try { await fetch("/api/language", {method: "POST", body: JSON.stringify({language: g})}); } catch (x) {}  // datas e avisos na USB Screen
        if (window.usbmonBeforeReload) window.usbmonBeforeReload();  // o editor volta pra mesma aba/layout
        location.reload();
      };
    }
    // o idioma vale pra tudo (editor, painel e a propria USB Screen): o servidor e quem manda
    fetch("/api/language").then(r => r.json()).then(j => {
      if (j && j.language && j.language !== LANG) {
        try { localStorage.setItem("usbscreen_lang", j.language); } catch (x) {}
        if (window.usbmonBeforeReload) window.usbmonBeforeReload();
        location.reload();
      }
    }).catch(() => {});
    if (LANG === "pt") return;
    document.documentElement.lang = LANG === "zh" ? "zh-CN" : LANG;
    translateNode(document.body);
    new MutationObserver(muts => {
      for (const m of muts) {
        if (m.type === "characterData") translateNode(m.target);
        else if (m.type === "attributes") translateNode(m.target);
        else m.addedNodes.forEach(translateNode);
      }
    }).observe(document.body, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["title", "placeholder", "label"]});
  }

  // caixas do navegador
  const _a = window.alert, _c = window.confirm, _p = window.prompt;
  window.alert = m => _a(tr(m));
  window.confirm = m => _c(tr(m));
  window.prompt = (m, d) => _p(tr(m), d);

  window.I18N = {tr, LANGS, get lang() { return LANG; }};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
