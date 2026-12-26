error id: file://<WORKSPACE>/Main.scala:
file://<WORKSPACE>/Main.scala
empty definition using pc, found symbol in pc: 
empty definition using semanticdb
empty definition using fallback
non-local guesses:
	 -readLine.
	 -readLine#
	 -readLine().
	 -scala/Predef.readLine.
	 -scala/Predef.readLine#
	 -scala/Predef.readLine().
offset: 175
uri: file://<WORKSPACE>/Main.scala
text:
```scala
import scala.io.StdIn
object Main {
  def main(args: Array[String]): Unit = {
    val iTest = readInt()
    while (iTest > 0) {
      val n = readInt()
      val arr = readLin@@e().split(" ").map(_.toInt)
      println(arr.max)
    }
  }
}

```


#### Short summary: 

empty definition using pc, found symbol in pc: 