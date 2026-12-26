package hw5

import org.antlr.v4.runtime._
import org.antlr.v4.runtime.tree.{TerminalNode}

import scala.collection.immutable.HashMap 
import scala.collection.JavaConverters._
import LetRecAnnotParser._


class TpeVisitor extends LetRecAnnotParserBaseVisitor[Type] {
  override def visitTpe(ctx: TpeContext): Type = {
    ctx.tpe().size() match {
      case 0 => ctx.getText match {
        case "int" => IntType
        case "bool" => BoolType
        case _ => throw new Exception(s"incorrect type annotation ${ctx.getText}")
      }
      case 1 => visit(ctx.tpe(0))
      case 2 => ProcType(visit(ctx.tpe(0)), visit(ctx.tpe(1)))
      case _ => throw new Exception(s"unexpected ${ctx.getText}")
    }
  }
}

class LetRecAnnotVisitor extends LetRecAnnotParserBaseVisitor[Expr] {
  override def visitInteger(ctx: IntegerContext): Const = {
    val exprText = ctx.getText
    Const(exprText.toInt)
  }
  override def visitId(ctx: IdContext): Var = {
    val exprText = ctx.getText
    Var(exprText)
  }
  

  override def visitTrueval(ctx: TruevalContext): BoolExpr = BoolExpr(true)
  override def visitFalseval(ctx: FalsevalContext): BoolExpr = BoolExpr(false)

  override def visitExpr(ctx: ExprContext): Expr = {
     val tpeVisitor = new TpeVisitor()
    ctx.getChild(0).toString match {
      case "ReadBool" => ReadBool()
      case "ReadInt" => ReadInt()
      case "iszero" => Iszero(visit(ctx.getChild(1)))
      case "if" => Ite(visit(ctx.expr(0)), visit(ctx.expr(1)), visit(ctx.expr(2)))
      case "let" => Let(visitId(ctx.id(0)), visit(ctx.expr(0)), visit(ctx.expr(1)))
      case "letrec" => LetRecAnnot(visitId(ctx.id(0)),visitId(ctx.id(1)), tpeVisitor.visit(ctx.tpe(0)), tpeVisitor.visit(ctx.tpe(1)), visit(ctx.expr(0)), visit(ctx.expr(1)))
      case "proc" => ProcAnnot(visitId(ctx.id(0)),
      tpeVisitor.visit(ctx.tpe(0)), visitExpr(ctx.expr(0)))
      case "(" => Paren(visit(ctx.expr(0)))
      case _ => 
        ctx.getChildCount match {
          case 1 => visit(ctx.getChild(0))
          case 2 => PCall(visit(ctx.expr(0)),visit(ctx.expr(1)))
          case 3 => 
            ctx.getChild(1).toString match {
            case "+" => Add(visit(ctx.getChild(0)), visit(ctx.getChild(2)))
            case "-" => Sub(visit(ctx.getChild(0)), visit(ctx.getChild(2)))
            case unknown => throw new Exception(s"unknown token: ${unknown}")
          }
        }
    }
  }
} // LetRecVisitor


object LetRecAnnotParserDriver {
  
  

  def apply(program: String): Expr = {
    val charStream  = new ANTLRInputStream(program)
    val lexer       = new LetRecAnnotLexer(charStream)
    val tokens      = new CommonTokenStream(lexer)
  
    val parser      = new LetRecAnnotParser(tokens)
    
    val visitor     = new LetRecAnnotVisitor()
    val res         = visitor.visit(parser.expr())

    val r = res.asInstanceOf[Expr]
    r
  }
}

