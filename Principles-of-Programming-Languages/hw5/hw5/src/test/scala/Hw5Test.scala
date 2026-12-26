import hw5._
import scala.collection.immutable.HashMap
import scala.collection.JavaConverters._


class HwTest extends org.scalatest.funsuite.AnyFunSuite {

  val letRecAnnotTestCases = List (
    ("1", IntType),
    ("false", BoolType),
    ("ReadInt", IntType),
    ("ReadBool", BoolType),
    ("1 + 2", IntType),
    ("1 - 2", IntType),
    ("iszero 0", BoolType),
    ("if true then 1 else 2", IntType),
    ("(proc (x: int) 1)", ProcType(IntType, IntType)),
    ("(proc (x: int) 1) 2", IntType),
    ("let x = 10 in x + 1", IntType),
    ("letrec f(x: int): int = x + (f (x-1)) in f (2)", IntType),
    ("let x = 4 in let y = 5 in let z = x + y in z", IntType),
    ("letrec h(x: int): bool = if iszero(x) then false else if iszero(x - 1) then true else (h (x - 1)) in (h 7)", BoolType),
    ("let x = proc (y: int) y + 2 in let z = proc (w: int) w - 1 in (z (x 3))", IntType),
    ("let x = ReadInt in let y = if iszero(x) then 10 else 20 in y", IntType),
    ("(proc (x: int) (proc (y: int) x + y)) 4 5", IntType),
    ("let x = if ReadBool then 10 else 20 in let y = if iszero(x - 10) then false else true in y", BoolType)

)



val letRecTestCases = List(
  ("1", IntType),
  ("false", BoolType),
  ("1 + 2", IntType),
  ("1 - 2", IntType),
  ("iszero 0", BoolType),
  ("if true then 1 else 2", IntType),
  ("(proc x (1 + x))", ProcType(IntType, IntType)),
  ("(proc x 1) 2", IntType),
  ("let x = 10 in x + 1", IntType),
  ("letrec f(x) = x + (f (x-1)) in f (2)", IntType),
      ("ReadInt", IntType),
    ("ReadBool", BoolType),
    ("let x = ReadInt in x", IntType),
    ("let x = ReadBool in x", BoolType),
    ("let x = ReadInt in let y = ReadInt in x + y", IntType),
    ("let x = (proc y (iszero(y - 2))) in (x 4)", BoolType),
    ("let x = if ReadBool then 5 else 0 in let y = if iszero(x) then true else false in y", BoolType),
    ("letrec f(x) = if iszero(x) then 1 else x + (f (x - 1)) in (f 3)", IntType)
)
val letRecErrorCases: List[String] = List(
    "1 + true", 
    "if 1 then 2 else 3", 
    "(proc x x + 1) true", 
    "letrec f(x) = if x then 1 else (f 1) in f (true)", 
    "1 + (iszero 2)"
)

  
  letRecTestCases.map((a: (String, Type)) => {
    test(s"letRec test for exprToTyEqn: input: ${a._1}") {
      try {
        val res = new LetRecTypeChecker().typeOf(a._1)
        assert(res === a._2)
      }
      catch {
        case e: StackOverflowError => fail("Stack overflow!")
      }
    }
  })


  letRecErrorCases.map((a: String) => {
  test(s"letRec erorr test for input: ${a}") {
    assertThrows[TypeCheckFailed] {
      try {
        new LetRecTypeChecker().typeOf(a)
      }
      catch {
        case e: StackOverflowError => fail("Stack overflow!")
      }
    }
    }
  })

  val letRecAnnotErrorCases: List[String] = List(
    "1 + true", 
    "if 1 then 2 else 3", 
    "(proc (x: int) x) true", 
    "let x = 5 in iszero(x + ReadBool)", 
    "letrec f(x: bool): int = if x then 1 else (f 1) in f (true)", 
    "1 + (iszero 2)"
)

  letRecAnnotTestCases.map((a: (String, Type)) => {
      test(s"test for exprToTyEqn: input: ${a._1}") {
        try {
          val res = new LetRecAnnotTypeChecker().typeOf(a._1)
          assert(res === a._2)
        }
        catch {
          case e: StackOverflowError => fail("Stack overflow!")
        }
      }
    })


  letRecAnnotErrorCases.map((a: String) => {
  test(s"letRecAnnot erorr test for input: ${a}") {
    assertThrows[TypeCheckFailed] {
      try {
        new LetRecAnnotTypeChecker().typeOf(a)
      }
      catch {
        case e: StackOverflowError => fail("Stack overflow!")
      }
    }
    }
  })
}


