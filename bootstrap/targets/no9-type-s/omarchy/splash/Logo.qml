import QtQuick
import QtQuick.Shapes

// Replaces Omarchy's wordmark on the unlock screen, the login screen and the startup cover, which all load this file.
// They size it as 81x19 cells, centered, and set only `color`, so every other shade derives from that. The frame, the
// backdrop and the loose cells draw outside the item's bounds.
Item {
  id: logo

  property color color

  width: 810
  height: 190

  readonly property real cell: width / 81
  readonly property color shadow: Qt.alpha(color, 0.32)
  readonly property color ember: "#de6145"

  readonly property var wordmark: [
    ".................###.............................................................",
    "..#####......###########......#######....#######....#######....#...#......#...#..",
    ".#######....#############....########...########...########...##...##....##...##.",
    "###...###..###...###...###..###...###..###...###..###...###..###...###..###...###",
    "###...###..###...###...###..###...###..###...###..###...###..###...###..###...###",
    "###...###..###...###...###..###...###..###...###..###...##...###...###..###...###",
    "###...###..###...###...###..###...###..###...###..###...#....###...###..###...###",
    "###...###..###...###...###..###...###..###...###..###........###...###..###...###",
    "###...###..###...###...###.##########.#########...###.......###########.#########",
    "###...###..###...###...###.##########.########....###......###########..#########",
    "###...###..###...###...###..###...###..###........###........###...###........###",
    "###...###..###...###...###..###...###.##########..###...#....###...###...##...###",
    "###...###..###...###...###..###...###.##########..###...##...###...###..###...###",
    "###...###..###...###...###..###...###..###...###..###...###..###...###..###...###",
    "###...###..###...###...###..###...###..###...###..###...###..###...###..###...###",
    ".#######....##...###...##...###...##...###...###..########...###...##....#######.",
    "..#####......#...###...#....###...#....###...###..#######....###...#......#####..",
    ".......................................###...##..................................",
    ".......................................###...#..................................."
  ]

  // Cells break off from the C rightwards. The fixed seed gives every screen the same picture, so handoffs don't flicker.
  readonly property var cells: {
    let seed = 20451
    const random = () => (seed = seed * 16807 % 2147483647) / 2147483647
    const result = { intact: [], loose: [] }
    wordmark.forEach((row, y) => {
      for (let x = 0; x < row.length; x++) {
        if (row[x] !== "#") continue
        const decay = Math.max(0, (x - 50) / 30)
        const [breaks, lift, shrink, drift] = [random(), random(), random(), random()]
        if (breaks > decay * 0.62) result.intact.push({ x, y })
        else if (lift >= 0.25) result.loose.push({
          x: x + decay * (1 + 13 * drift * drift),
          y: y - decay * (lift * 11 - 2.5),
          size: 1 - 0.65 * shrink,
          opacity: 1 - 0.55 * drift,
          ember: shrink > 0.86
        })
      }
    })
    return result
  }

  function rect(x, y, width, height) {
    const [left, top, right, bottom] = [x, y, x + width, y + height].map(v => v * cell)
    return `M${left} ${top}H${right}V${bottom}H${left}Z`
  }

  component Fill: Shape {
    id: fill
    property color color
    property string path
    anchors.fill: parent

    ShapePath {
      fillColor: fill.color
      strokeColor: "transparent"
      fillRule: ShapePath.WindingFill
      PathSvg { path: fill.path }
    }
  }

  component Label: Text {
    y: -13.15 * logo.cell - height / 2
    textFormat: Text.PlainText
    font.family: mono.name
    font.pixelSize: 1.7 * logo.cell
    color: logo.color
  }

  FontLoader {
    id: mono
    source: "file:///usr/share/fonts/noto/NotoSansMono-Regular.ttf"
  }

  // Past the edges of any display here; the window clips it.
  Fill {
    color: Qt.alpha(logo.color, 0.055)
    path: {
      let lines = ""
      for (let i = -150; i <= 150; i++) lines += logo.rect(40.5 + i * 1.2, -100, 0.1, 219) + logo.rect(-139.5, 9.5 + i * 1.2, 360, 0.1)
      return lines
    }
  }

  Rectangle {
    y: -14 * logo.cell
    width: 1.6 * logo.cell
    height: width
    color: logo.ember
  }

  Label {
    x: 2.8 * logo.cell
    text: "BLACK BOX SEALED"
    font.letterSpacing: 0.3 * logo.cell
  }

  Label {
    anchors.right: parent.right
    text: "no9-type-s"
  }

  Fill {
    color: logo.color
    path: [[0, 56], [57.2, 6], [64, 3.4], [68.4, 1.8], [71.6, 0.8], [74, 0.4]].map(([x, width]) => logo.rect(x, -11, width, 0.2)).join("")
  }

  Fill {
    color: logo.shadow
    path: {
      let marks = logo.rect(0, -10.4, 60, 0.1)
      for (let i = 0; i <= 27; i++) {
        if (i < 20 || i === 22 || i === 25) marks += logo.rect(i * 2.993, -10, 0.2, i % 9 ? 0.4 : 0.9)
      }
      return marks
    }
  }

  Fill {
    color: logo.shadow
    path: logo.cells.intact.map(({ x, y }) => logo.rect(x + 0.6, y + 0.6, 1, 1)).join("")
  }

  Fill {
    color: logo.color
    path: logo.cells.intact.map(({ x, y }) => logo.rect(x, y, 1, 1)).join("")
  }

  Repeater {
    model: logo.cells.loose

    Rectangle {
      required property var modelData
      x: modelData.x * logo.cell
      y: modelData.y * logo.cell
      width: modelData.size * logo.cell
      height: width
      opacity: modelData.opacity
      color: modelData.ember ? logo.ember : logo.color
    }
  }
}
