import json, os
from jsonschema import validate

ALLOWED = {
    "search_financial_documents",
    "get_financial_table",
    "query_verified_financial_facts",
}


def approve(name, args, document_id, schemas, seen):
    if name not in ALLOWED or name not in schemas or not document_id:
        raise ValueError("Tool or scope denied")
    args = dict(args)
    args["document_id"] = document_id
    if name == "search_financial_documents":
        args.setdefault("k", 5)
        if type(args["k"]) is not int or not 1 <= args["k"] <= 10:
            raise ValueError("Invalid k")
    schema = schemas[name]
    validate(args, schema)
    if set(args) - set(schema.get("properties", {})):
        raise ValueError("Unexpected arguments")
    sig = json.dumps([name, args], sort_keys=True)
    if sig in seen:
        raise ValueError("Duplicate call")
    return args, sig
