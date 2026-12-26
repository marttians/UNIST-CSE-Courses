error id: file://<WORKSPACE>/src/main/scala/Hw5.scala:scala/Boolean#
file://<WORKSPACE>/src/main/scala/Hw5.scala
empty definition using pc, found symbol in pc: scala/Boolean#
empty definition using semanticdb
empty definition using fallback
non-local guesses:
	 -Boolean#
	 -scala/Predef.Boolean#
offset: 301
uri: file://<WORKSPACE>/src/main/scala/Hw5.scala
text:
```scala
package hw5
import scala.collection.immutable.HashMap 


/*
  Definition of types for the language.
  Printing each type will give you a string representation of the type.
  Occur check is implemented for TypeVar to help you implement the algorithm.
*/
sealed trait Type {
  def occur(that: TypeVar): @@Boolean
}
case object IntType extends Type {
  override def toString = "int"
  override def occur(that: TypeVar): Boolean = {
    false
  }
}
case object BoolType extends Type {
  override def toString = "bool"
  override def occur(that: TypeVar): Boolean = {
    false
  }
}
case class ProcType(arg: Type, ret: Type) extends Type{
  override def toString = s"(${arg} -> ${ret})"
  override def occur(that: TypeVar): Boolean = {
    arg.occur(that) || ret.occur(that)
  }
}
case class TypeVar(str: String) extends Type{
  override def toString = "T_{" ++ str ++ "}"
  override def occur(that: TypeVar) = {
    str == that.str
  }
}

/*
  Definition of the type environments
*/
case class TypeEnv(hashmap: HashMap[Var,Type] = HashMap[Var,Type]()) {
  def apply(variable: Var): Option[Type] = {
    if (hashmap.contains(variable))
      Some(hashmap(variable))
    else
      None
  }
  def exists(v: Var): Boolean = hashmap.contains(v)
  def add(v: Var, value: Type) = TypeEnv(hashmap + (v -> value))
}


/*
  Definition of the language.
  For brevity, we define one abstract syntax encompassing both annotated and unannotated languages.
  Each type checker can just assume that they're getting the programs in right language as inputs. (e.g., LetRecAnnot does not need to handle Proc or LetRec)
*/

/*
  common
*/
sealed trait Program
sealed trait Expr extends Program
case class ReadInt() extends Expr
case class ReadBool() extends Expr
case class Const(n: Int) extends Expr
case class Var(s: String) extends Expr
case class BoolExpr(b: Boolean) extends Expr
case class Add(l: Expr, r: Expr) extends Expr
case class Sub(l: Expr, r: Expr) extends Expr
case class Iszero(c: Expr) extends Expr
case class Ite(c: Expr, t: Expr, f: Expr) extends Expr
case class Let(name: Var, value: Expr, body: Expr) extends Expr
case class Paren(expr: Expr) extends Expr
case class PCall(ftn: Expr, arg: Expr) extends Expr
/*
Only for unannotated
*/
case class Proc(v: Var, expr: Expr) extends Expr
case class LetRec(fname: Var, aname: Var, fbody: Expr, ibody: Expr) extends Expr 
/*
Only for annotated
*/
case class ProcAnnot(v: Var, atype: Type, expr: Expr) extends Expr
case class LetRecAnnot(fname: Var, aname: Var, atype: Type, rtype: Type, fbody: Expr, ibody: Expr) extends Expr


/*
On failure, you must throw this.
*/
case class TypeCheckFailed(msg: String = "TypeCheckFailed", cause: Throwable = None.orNull) extends Exception




class LetRecAnnotTypeChecker {

  def typeOfWithEnv(expr: Program, env: TypeEnv): Type = {
    expr match {
      case ReadInt() => IntType
      case ReadBool() => BoolType
      case Const(_) => IntType
      case BoolExpr(_) => BoolType
      case v: Var =>
        env(v) match {
          case Some(t) => t
          case None => throw TypeCheckFailed(s"unbound variable: ${v}")
        }

      case Add(l, r) =>
        val lt = typeOfWithEnv(l, env)
        val rt = typeOfWithEnv(r, env)
        if (lt == IntType && rt == IntType) IntType
        else throw TypeCheckFailed(s"Add expects int + int, got ${lt} + ${rt}")

      case Sub(l, r) =>
        val lt = typeOfWithEnv(l, env)
        val rt = typeOfWithEnv(r, env)
        if (lt == IntType && rt == IntType) IntType
        else throw TypeCheckFailed(s"Sub expects int - int, got ${lt} - ${rt}")

      case Iszero(c) =>
        val ct = typeOfWithEnv(c, env)
        if (ct == IntType) BoolType
        else throw TypeCheckFailed(s"iszero expects int, got ${ct}")

      case Ite(c, t, f) =>
        val ct = typeOfWithEnv(c, env)
        if (ct != BoolType) throw TypeCheckFailed(s"if condition must be bool, got ${ct}")
        val tt = typeOfWithEnv(t, env)
        val ft = typeOfWithEnv(f, env)
        if (tt == ft) tt
        else throw TypeCheckFailed(s"if branches must have same type, got ${tt} and ${ft}")

      case Let(name, value, body) =>
        val vt = typeOfWithEnv(value, env)
        typeOfWithEnv(body, env.add(name, vt))

      case Paren(e) =>
        typeOfWithEnv(e, env)

      case ProcAnnot(v, atype, body) =>
        val bt = typeOfWithEnv(body, env.add(v, atype))
        ProcType(atype, bt)

      case PCall(ftn, arg) =>
        typeOfWithEnv(ftn, env) match {
          case ProcType(paramT, retT) =>
            val argT = typeOfWithEnv(arg, env)
            if (argT == paramT) retT
            else throw TypeCheckFailed(s"function expected ${paramT}, got ${argT}")
          case other =>
            throw TypeCheckFailed(s"attempted to call a non-procedure: ${other}")
        }

      case LetRecAnnot(fname, aname, atype, rtype, fbody, ibody) =>
        val ftype = ProcType(atype, rtype)
        val envWithF = env.add(fname, ftype)
        val envForBody = envWithF.add(aname, atype)
        val bodyT = typeOfWithEnv(fbody, envForBody)
        if (bodyT != rtype) throw TypeCheckFailed(s"letrec body expected ${rtype}, got ${bodyT}")
        typeOfWithEnv(ibody, envWithF)

      // This checker is only for annotated language
      case other =>
        throw TypeCheckFailed(s"Unsupported expression in annotated checker: ${other}")
    }
  }

  
  def typeOf(program: String): Type = {
    val parsed = LetRecAnnotParserDriver(program)
    typeOfWithEnv(parsed, TypeEnv(HashMap[Var,Type]()))
  }


}


/*
The skeletone for type inference.
*/
class LetRecTypeChecker {


  trait TyEqnLike {
    def &&(that: TyEqnLike): TyEqnLike
  }
  case object EmptyTyEqn extends TyEqnLike {
    override def &&(that: TyEqnLike): TyEqnLike = {
      that
    }
  }
  case class TyEqn(lhs: Type, rhs: Type, next: TyEqnLike = EmptyTyEqn) extends TyEqnLike {
    override def &&(that: TyEqnLike): TyEqnLike = {
      next match {
        case EmptyTyEqn => TyEqn(lhs, rhs, that)
        case _ => TyEqn(lhs, rhs, next && that)
      }
    }
    override def toString = {
      next match {
        case EmptyTyEqn => s"(${lhs} == ${rhs})"
        case _ => s"(${lhs} == ${rhs}) && ${next}"
      }
    }
  }


  /*
  TypeVarFactory is a factory for generating fresh type variables.
  */

  object TypeVarFactory {
    var top = 0
    def getType(): TypeVar = {
      top = top + 1
      TypeVar(top.toString)
    }
  }


/*
This case class defined the substitution with some helper functions.
*/
case class Subs(hashmap: HashMap[TypeVar,Type] = HashMap[TypeVar,Type]()) {
  def isEmpty() = {
    hashmap.isEmpty
  }
  def apply(t: Type): Type = {
      t match {
          case v: TypeVar => {
            if (exists(v)) {
              hashmap(v)
            }
            else {
              v
            }
          }
          case ProcType(arg, ret) => ProcType(apply(arg), apply(ret))
          case _ => t
      }
  }
  def exists(typeVar: TypeVar) = {
    hashmap.contains(typeVar)
  }
  def replace(typeVar: TypeVar, toTpe: Type, fromTpe: Type): Type = {
    fromTpe match {
      case v: TypeVar => {
        if (v == typeVar) {
          toTpe
        }
        else {
          v
        }
      }
      case ProcType(arg, ret) => ProcType(replace(typeVar, toTpe, arg), replace(typeVar, toTpe, ret))
      case _ => fromTpe
    }
  }
  def append(typeVar: TypeVar, tpe: Type) = {
    println(s"before: ${hashmap}")
    val nm = hashmap.map(x => {
      x._1 -> replace(typeVar, tpe, x._2)
    }) ++ HashMap(typeVar -> tpe)
    println(s"after: ${nm}")
    Subs(nm)
    
  }
}

  
  def exprToTyEqn(expr: Expr, tpe: Type, env: TypeEnv): TyEqnLike = {
    import TypeVarFactory._
    expr match {
      case ReadInt() => TyEqn(tpe, IntType)
      case ReadBool() => TyEqn(tpe, BoolType)
      case Const(_) => TyEqn(tpe, IntType)
      case BoolExpr(_) => TyEqn(tpe, BoolType)

      case v: Var =>
        env(v) match {
          case Some(tv) => TyEqn(tpe, tv)
          case None => throw TypeCheckFailed(s"unbound variable: ${v}")
        }

      case Add(l, r) =>
        TyEqn(tpe, IntType) &&
          exprToTyEqn(l, IntType, env) &&
          exprToTyEqn(r, IntType, env)

      case Sub(l, r) =>
        TyEqn(tpe, IntType) &&
          exprToTyEqn(l, IntType, env) &&
          exprToTyEqn(r, IntType, env)

      case Iszero(c) =>
        TyEqn(tpe, BoolType) &&
          exprToTyEqn(c, IntType, env)

      case Ite(c, thn, els) =>
        exprToTyEqn(c, BoolType, env) &&
          exprToTyEqn(thn, tpe, env) &&
          exprToTyEqn(els, tpe, env)

      case Let(name, value, body) =>
        val alpha = getType()
        exprToTyEqn(value, alpha, env) &&
          exprToTyEqn(body, tpe, env.add(name, alpha))

      case Paren(e) =>
        exprToTyEqn(e, tpe, env)

      case Proc(v, body) =>
        val a1 = getType()
        val a2 = getType()
        TyEqn(tpe, ProcType(a1, a2)) &&
          exprToTyEqn(body, a2, env.add(v, a1))

      case PCall(ftn, arg) =>
        val a = getType()
        exprToTyEqn(ftn, ProcType(a, tpe), env) &&
          exprToTyEqn(arg, a, env)

      case LetRec(fname, aname, fbody, ibody) =>
        val a1 = getType()
        val a2 = getType()
        val ftype = ProcType(a1, a2)
        val envWithF = env.add(fname, ftype)
        val envForFBody = envWithF.add(aname, a1)
        exprToTyEqn(fbody, a2, envForFBody) &&
          exprToTyEqn(ibody, tpe, envWithF)

      // This checker is only for unannotated language
      case other =>
        throw TypeCheckFailed(s"unsupported expr: ${other}")
    }
  }

  def unify(lhs: Type, rhs: Type, subs: Subs): Subs = {
    if (lhs == rhs) subs
    else (lhs, rhs) match {
      case (v: TypeVar, t) =>
        if (t.occur(v)) throw TypeCheckFailed(s"occur check failed: ${v} occurs in ${t}")
        else subs.append(v, t)

      case (t, v: TypeVar) =>
        if (t.occur(v)) throw TypeCheckFailed(s"occur check failed: ${v} occurs in ${t}")
        else subs.append(v, t)

      case (ProcType(a1, r1), ProcType(a2, r2)) =>
        val s1 = unify(subs(a1), subs(a2), subs)
        unify(s1(r1), s1(r2), s1)

      case _ =>
        throw TypeCheckFailed(s"cannot unify ${lhs} with ${rhs}")
    }
  }

  def unifyAll(typeEqn: TyEqnLike, subs: Subs): Subs = {
    typeEqn match {
      case EmptyTyEqn => subs
      case TyEqn(lhs, rhs, tail) => {
        val unified = unify(subs(lhs), subs(rhs), subs)
        unifyAll(tail, unified)
      }
    }
  }



  def typeOf(program: String): Type = {
    val parsed = LetRecParserDriver(program)
    val candVar = TypeVar("t")
    val tyEqn = exprToTyEqn(parsed, candVar, TypeEnv())
    println(tyEqn)
    val subs = unifyAll(tyEqn, Subs())
    subs(candVar)
  }

}



object Hw5App extends App {

  val programAnnot = """
  letrec fibo(x: int): int = 
    if iszero x then 0 else
      (if iszero x - 1 then 1 else 
        (fibo(x-1)) + (fibo(x-2))) in fibo 10
  """

    val program = """(proc x (1 + x))"""

  val res = new LetRecAnnotTypeChecker().typeOf(programAnnot)
  println(s"type for programAnnot is: ${res}")
  val test = "let x = proc (y: int) y + 2 in let z = proc (w: int) w - 1 in (z (x 3))"
  val res2 = new LetRecTypeChecker().typeOf(program)
  println(s"inferred type is: ${res2}")
  

}
```


#### Short summary: 

empty definition using pc, found symbol in pc: scala/Boolean#