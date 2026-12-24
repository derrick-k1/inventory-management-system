"""Mock in-memory inventory data modeled after OpenFoodFacts product payloads."""

from copy import deepcopy

# Simulated database array mirroring OpenFoodFacts fields alongside retail metadata
INITIAL_INVENTORY = [
    {
        "id": 1,
        "barcode": "0025293002500",
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "ingredients_text": (
            "Filtered water, almonds, cane sugar, calcium carbonate, sea salt, "
            "potassium citrate, sunflower lecithin, gellan gum."
        ),
        "categories": "Plant-based foods and beverages, Almond milks",
        "price": 4.99,
        "stock": 25,
        "source": "openfoodfacts",
    },
    {
        "id": 2,
        "barcode": "0016000275263",
        "product_name": "Honey Nut Cheerios",
        "brands": "General Mills",
        "ingredients_text": (
            "Whole grain oats, sugar, oat bran, corn starch, honey, brown sugar syrup, "
            "salt, tripotassium phosphate, canola oil, natural almond flavor."
        ),
        "categories": "Breakfast cereals",
        "price": 5.49,
        "stock": 40,
        "source": "openfoodfacts",
    },
    {
        "id": 3,
        "barcode": "3017620422003",
        "product_name": "Nutella",
        "brands": "Ferrero",
        "ingredients_text": (
            "Sugar, palm oil, hazelnuts, skimmed milk powder, fat-reduced cocoa, "
            "lecithins (soya), vanillin."
        ),
        "categories": "Spreads, Hazelnut spreads",
        "price": 6.29,
        "stock": 18,
        "source": "openfoodfacts",
    },
]


def get_initial_inventory():
    """Return a fresh copy of the seed inventory array."""
    return deepcopy(INITIAL_INVENTORY)
