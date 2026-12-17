import json
import re

from app.services.operations_assistant import MODEL, SYSTEM_PROMPT, generate_final_answer, get_api_key


QUESTION = "Stoğu 100 veya daha az olan en fazla 1 ürünü göster."


def build_result(quantity: int | None) -> dict:
    products = []
    if quantity is not None:
        products.append({
            "id": 28,
            "name": "Brown Bag",
            "sku": "BAG-001",
            "source": "woocommerce",
            "stock_quantity": quantity,
        })
    return {"threshold": 100, "limit": 1, "returned_count": len(products), "products": products}


def contains_expected_terms(answer: str, quantity: int | None) -> bool:
    mentions_product = "brown bag" in answer.casefold()
    if quantity is None:
        return not mentions_product
    return mentions_product and re.search(rf"(?<!\d){quantity}(?!\d)", answer) is not None


def main() -> None:
    api_key = get_api_key()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": QUESTION},
    ]
    cases = [("stock_30", 30), ("stock_17", 17), ("empty", None)]
    passed = 0
    print(f"Model: {MODEL}")

    for case_id, quantity in cases:
        call = {
            "id": f"call_{case_id}",
            "type": "function",
            "function": {
                "name": "get_low_stock_products",
                "arguments": json.dumps({"threshold": 100, "limit": 1}),
            },
        }
        result = build_result(quantity)
        answer = generate_final_answer(api_key, messages, call, result)
        matched = contains_expected_terms(answer, quantity)
        passed += int(matched)
        print(f"\nCASE: {case_id}")
        print(f"TOOL: {json.dumps(result, ensure_ascii=False)}")
        print(f"ANSWER: {answer}")
        print(f"TERM CHECK: {'PASS' if matched else 'FAIL'}")

    print(f"\nTerm checks passed: {passed}/{len(cases)}")
    if passed != len(cases):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
