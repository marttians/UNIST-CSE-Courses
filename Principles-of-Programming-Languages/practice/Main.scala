import scala.io.StdIn

object Main {
  def main(args: Array[String]): Unit = {
    var t = StdIn.readInt()            
    while (t > 0) {
      val n   = StdIn.readInt()          
      val arr = StdIn.readLine().split(" ").map(_.toInt)
      println(arr.max)
      t -= 1
    }
  }
}
