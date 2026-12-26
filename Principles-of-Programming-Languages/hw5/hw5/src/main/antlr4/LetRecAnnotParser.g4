parser grammar LetRecAnnotParser;

options {tokenVocab=LetRecAnnotLexer;}

program: expr EOF;
tpe: TYPE_INT | TYPE_BOOL
    | LPAREN tpe RPAREN
    | tpe ARROW tpe
    ;
expr: integer | trueval | falseval | READINT | READBOOL
    | id
    | expr (PLUS | MINUS | STAR | SLASH) expr
    | ISZERO expr
    | IF expr THEN expr ELSE expr
    | LET id EQ expr IN expr
    | LETREC id LPAREN id COLON tpe RPAREN COLON tpe EQ expr IN expr
    | PROC LPAREN id COLON tpe RPAREN expr
    | PROC id COLON tpe  expr
    | LPAREN expr RPAREN
    | expr expr
    ;


integer: INT;
id: ID;
trueval: TRUE;
falseval: FALSE;
