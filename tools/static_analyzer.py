import ast

from tools.verification_schemas import (
    SandboxLimits,
    SecurityIssue,
    StaticAnalysisResult
)


ALLOWED_FUNCTIONS = {
    "print",
    "range",
    "len",
    "sum",
    "min",
    "max",
    "abs",
    "round",
    "int",
    "float",
    "str",
    "bool",
    "list",
    "tuple",
    "dict",
    "set",
    "sorted",
    "enumerate",
    "zip",
    "all",
    "any"
}


ALLOWED_NODES = (
    ast.Module,
    ast.Expr,
    ast.Assign,
    ast.AugAssign,
    ast.Name,
    ast.Constant,
    ast.Load,
    ast.Store,
    ast.BinOp,
    ast.UnaryOp,
    ast.BoolOp,
    ast.Compare,
    ast.If,
    ast.IfExp,
    ast.For,
    ast.While,
    ast.Break,
    ast.Continue,
    ast.Pass,
    ast.List,
    ast.Tuple,
    ast.Dict,
    ast.Set,
    ast.Subscript,
    ast.Slice,
    ast.Call,
    ast.keyword,
    ast.FunctionDef,
    ast.arguments,
    ast.arg,
    ast.Return,
    ast.Assert,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.UAdd,
    ast.USub,
    ast.Not,
    ast.And,
    ast.Or,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
    ast.Is,
    ast.IsNot
)


MAX_AST_NODES = 1500


def make_issue(
    message,
    line=None,
    category="security"
):

    return SecurityIssue(
        category=category,
        severity="critique",
        message=message,
        line=line
    )


def analyze_code(
    code: str,
    limits: SandboxLimits | None = None
) -> StaticAnalysisResult:

    limits = limits or SandboxLimits()

    issues = []

    # Verification de la taille

    if len(code) > limits.max_code_chars:

        return StaticAnalysisResult(
            syntax_valid=False,
            security_passed=False,
            issues=[
                make_issue(
                    "Taille maximale du code depassee.",
                    category="resource"
                )
            ]
        )

    if not code.strip():

        return StaticAnalysisResult(
            syntax_valid=False,
            security_passed=False,
            issues=[
                make_issue(
                    "Programme vide.",
                    category="validation"
                )
            ]
        )

    # Analyse syntaxique sans execution

    try:

        tree = ast.parse(
            code,
            mode="exec"
        )

        compile(tree, "<analysis>", "exec")

    except SyntaxError as error:

        return StaticAnalysisResult(
            syntax_valid=False,
            security_passed=False,
            issues=[
                make_issue(
                    error.msg,
                    line=error.lineno,
                    category="syntax"
                )
            ]
        )

    except (ValueError, RecursionError):

        return StaticAnalysisResult(
            syntax_valid=False,
            security_passed=False,
            issues=[
                make_issue(
                    "Structure syntaxique non analysee.",
                    category="resource"
                )
            ]
        )

    nodes = list(ast.walk(tree))

    if len(nodes) > MAX_AST_NODES:

        return StaticAnalysisResult(
            syntax_valid=True,
            security_passed=False,
            issues=[
                make_issue(
                    "Complexite AST maximale depassee.",
                    category="resource"
                )
            ]
        )

    # Fonctions definies dans le programme

    user_functions = {
        node.name
        for node in nodes
        if isinstance(node, ast.FunctionDef)
    }

    allowed_calls = (
        ALLOWED_FUNCTIONS | user_functions
    )

    # Verification de chaque instruction

    for node in nodes:

        line = getattr(node, "lineno", None)

        if not isinstance(node, ALLOWED_NODES):

            issues.append(
                make_issue(
                    f"Instruction interdite : "
                    f"{type(node).__name__}",
                    line
                )
            )

        if isinstance(node, ast.Name):

            if node.id.startswith("_"):

                issues.append(
                    make_issue(
                        f"Identifiant interdit : {node.id}",
                        line
                    )
                )

        if isinstance(node, ast.arg):

            if node.arg.startswith("_"):

                issues.append(
                    make_issue(
                        "Parametre prive interdit.",
                        line
                    )
                )

        if isinstance(node, ast.FunctionDef):

            if (
                node.name.startswith("_")
                or node.name in ALLOWED_FUNCTIONS
            ):

                issues.append(
                    make_issue(
                        "Nom de fonction interdit.",
                        line
                    )
                )

            if node.decorator_list:

                issues.append(
                    make_issue(
                        "Decorateurs interdits.",
                        line
                    )
                )

        if isinstance(node, ast.Call):

            if not isinstance(node.func, ast.Name):

                issues.append(
                    make_issue(
                        "Appel indirect interdit.",
                        line
                    )
                )

            elif node.func.id not in allowed_calls:

                issues.append(
                    make_issue(
                        f"Fonction non autorisee : "
                        f"{node.func.id}",
                        line
                    )
                )

    return StaticAnalysisResult(
        syntax_valid=True,
        security_passed=not issues,
        issues=issues
    )
