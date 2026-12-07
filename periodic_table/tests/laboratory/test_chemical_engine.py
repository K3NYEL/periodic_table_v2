import json

import pytest

from domain.elements import ELEMENTS_BY_NUMBER
from laboratory.api import ElementData, ReactantAmount, ReactionAPI
from dataclasses import replace

from laboratory.chemistry import (
    ChemicalReaction,
    ChemicalReactionEngine,
    ElementRecord,
    DuplicateReactionError,
    EquationBalancingError,
    FormulaParseError,
    OxidationStateChange,
    ReactionConditionObservation,
    ReactionCatalog,
    ReactionConditions,
    ReactionSupport,
    ReactionValidationError,
    ReactionType,
    ScientificVerificationStatus,
    SpeciesAmount,
    StoichiometricSpecies,
    UnsupportedReactionError,
    analyze_redox,
    balance_equation,
    parse_formula,
)


def _api() -> ReactionAPI:
    elements = {
        number: ElementData(
            number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.weight.strip("()")),
        )
        for number, element in ELEMENTS_BY_NUMBER.items()
    }
    return ReactionAPI(elements)


def test_element_atom_molecule_and_compound_are_distinct_species():
    api = _api()
    atom = api.species_from_formula("H")
    molecule_ascii = api.species_from_formula("H2")
    molecule_unicode = api.species_from_formula("H₂")
    compound = api.species_from_formula("H₂O")

    assert atom.composition == {1: 1}
    assert molecule_ascii.composition == {1: 2}
    assert molecule_ascii.identity == molecule_unicode.identity
    assert compound.composition == {1: 2, 8: 1}
    assert len({atom.identity, molecule_ascii.identity, compound.identity}) == 3


def test_formula_parser_supports_nested_groups_and_ionic_charge():
    symbols = {"Al": 13, "S": 16, "O": 8, "K": 19, "Fe": 26, "C": 6, "N": 7}
    sulfate = parse_formula("Al₂(SO₄)₃", symbols)
    complex_ion = parse_formula("K₄[Fe(CN)₆]", symbols)
    charged = parse_formula("SO₄^2-", symbols)

    assert sulfate.composition == {8: 12, 13: 2, 16: 3}
    assert complex_ion.composition == {6: 6, 7: 6, 19: 4, 26: 1}
    assert charged.composition == {8: 4, 16: 1}
    assert charged.charge == -2


@pytest.mark.parametrize("formula", ["", "H0", "Xx", "H(OH", "H2)", "2H"])
def test_formula_parser_rejects_invalid_or_unknown_formulas(formula):
    with pytest.raises(FormulaParseError):
        parse_formula(formula, {"H": 1, "O": 8})


def test_all_15_legacy_reactions_migrate_and_validate():
    api = _api()
    engine = api.chemical_engine

    assert len(engine.reactions) == 15
    assert len({reaction.id for reaction in engine.reactions}) == 15
    assert all(reaction.validation_status == "validated" for reaction in engine.reactions)
    assert all(reaction.provenance for reaction in engine.reactions)
    assert all(
        reaction.scientific_verification_status
        == ScientificVerificationStatus.UNVERIFIED
        for reaction in engine.reactions
    )


def test_species_api_calculates_water_stoichiometry_without_losing_species_identity():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")

    result = api.simulate_species(
        [SpeciesAmount(hydrogen, 4), SpeciesAmount(oxygen, 3)],
        reaction_id="water-synthesis",
    )

    assert result.reaction.id == "water-synthesis"
    assert result.support == ReactionSupport.CONDITIONS_UNKNOWN
    assert result.reaction_extent_moles == 2
    assert result.products[0].species.formula == "H₂O"
    assert result.products[0].moles == 4
    assert result.products[0].mass_grams == pytest.approx(72.06, rel=1e-3)
    assert result.excess_reactants[oxygen.identity] == pytest.approx(1)
    assert result.mass_balance_valid is True
    assert result.input_mass_grams == pytest.approx(result.output_mass_grams)
    assert result.mass_balance_error_grams == pytest.approx(0, abs=1e-8)
    assert any("conditions were not supplied" in warning for warning in result.warnings)


def test_repeated_species_additions_are_combined():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")

    result = api.simulate_species(
        [
            SpeciesAmount(hydrogen, 1),
            SpeciesAmount(hydrogen, 3),
            SpeciesAmount(oxygen, 2),
        ]
    )

    assert result.reaction_extent_moles == 2
    assert result.products[0].moles == 4


def test_unsatisfied_conditions_do_not_predict_products():
    api = _api()
    water_reaction = next(
        item for item in api.chemical_engine.reactions
        if item.id == "water-synthesis"
    )
    water_reaction = replace(
        water_reaction,
        conditions=ReactionConditions(
            temperature_min_kelvin=500,
            temperature_max_kelvin=700,
        ),
    )
    engine = ChemicalReactionEngine([water_reaction])
    result = engine.simulate(
        [
            SpeciesAmount(api.species_from_formula("H₂"), 4),
            SpeciesAmount(api.species_from_formula("O₂"), 2),
        ],
        reaction_id="water-synthesis",
        condition_observation=ReactionConditionObservation(
            temperature_kelvin=400,
        ),
    )

    assert result.support == ReactionSupport.CONDITIONS_NOT_SATISFIED
    assert result.reaction_extent_moles == 0
    assert result.products[0].moles == 0
    assert result.products[0].mass_grams == 0
    assert result.limiting_reactants == ()


def test_engine_does_not_infer_unregistered_reactions_from_species():
    api = _api()
    with pytest.raises(UnsupportedReactionError):
        api.simulate_species(
            [
                SpeciesAmount(api.species_from_formula("H₂"), 1),
                SpeciesAmount(api.species_from_formula("Cl₂"), 1),
            ]
        )


def test_automatic_balancer_returns_smallest_integer_coefficients():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")
    water = api.species_from_formula("H₂O")

    reactant_coefficients, product_coefficients = balance_equation(
        [hydrogen, oxygen], [water]
    )

    assert reactant_coefficients == (2, 1)
    assert product_coefficients == (2,)


def test_balancer_accounts_for_electrical_charge():
    api = _api()
    proton = api.species_from_formula("H⁺")
    hydroxide = api.species_from_formula("OH⁻")
    water = api.species_from_formula("H₂O")

    assert balance_equation([proton, hydroxide], [water]) == ((1, 1), (1,))


def test_balancer_reports_ambiguous_product_sets():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")
    water = api.species_from_formula("H₂O")
    peroxide = api.species_from_formula("H₂O₂")

    with pytest.raises(EquationBalancingError, match="unique balancing ratio"):
        balance_equation([hydrogen, oxygen], [water, peroxide])


def test_catalog_searches_by_name_formula_and_element():
    api = _api()

    assert [item.id for item in api.search_reactions("water")] == [
        "water-synthesis"
    ]
    assert [item.id for item in api.search_reactions("H₂O")] == [
        "water-synthesis"
    ]
    assert "water-synthesis" in [
        item.id for item in api.search_reactions("O")
    ]


def test_catalog_rejects_duplicate_reaction_ids():
    api = _api()
    reaction = api.chemical_engine.reactions[0]

    with pytest.raises(DuplicateReactionError):
        ChemicalReactionEngine([reaction, reaction])


def test_structured_condition_assessment_distinguishes_satisfied_unknown_and_failed():
    api = _api()
    original = next(
        item for item in api.chemical_engine.reactions
        if item.id == "water-synthesis"
    )
    reaction = replace(
        original,
        conditions=ReactionConditions(
            temperature_min_kelvin=500,
            temperature_max_kelvin=700,
            pressure_min_pascal=100000,
            catalyst="documented-catalyst",
        ),
    )
    engine = ChemicalReactionEngine([reaction])
    reactants = [
        SpeciesAmount(api.species_from_formula("H₂"), 4),
        SpeciesAmount(api.species_from_formula("O₂"), 2),
    ]

    satisfied = engine.simulate(
        reactants,
        condition_observation=ReactionConditionObservation(
            temperature_kelvin=600,
            pressure_pascal=150000,
            catalyst="documented-catalyst",
        ),
    )
    unknown = engine.simulate(
        reactants,
        condition_observation=ReactionConditionObservation(
            temperature_kelvin=600,
            pressure_pascal=150000,
        ),
    )
    failed = engine.simulate(
        reactants,
        condition_observation=ReactionConditionObservation(
            temperature_kelvin=400,
            pressure_pascal=150000,
            catalyst="documented-catalyst",
        ),
    )

    assert satisfied.support == ReactionSupport.CONDITIONS_SATISFIED
    assert unknown.support == ReactionSupport.CONDITIONS_UNKNOWN
    assert failed.support == ReactionSupport.CONDITIONS_NOT_SATISFIED
    assert failed.reaction_extent_moles == 0
    assert all(product.moles == 0 for product in failed.products)


@pytest.mark.parametrize(
    "conditions",
    [
        {"catalyst": False},
        {"light_required": "false"},
        {"notes": None},
        {"temperature_kelvin": 500, "temperature_min_kelvin": 600},
        {"pressure_pascal": 100000, "pressure_max_pascal": 90000},
    ],
)
def test_reaction_conditions_reject_invalid_or_contradictory_values(conditions):
    with pytest.raises(ValueError):
        ReactionConditions(**conditions)


@pytest.mark.parametrize(
    "observation",
    [
        {"catalyst": False},
        {"solvent": 3},
        {"environment": []},
    ],
)
def test_condition_observations_reject_non_text_labels(observation):
    with pytest.raises(ValueError):
        ReactionConditionObservation(**observation)


def test_redox_analysis_uses_species_specific_oxidation_states_and_coefficients():
    api = _api()
    sodium = api.species_from_formula("Na")
    chlorine = api.species_from_formula("Cl₂")
    sodium_chloride = api.species_from_formula("NaCl")
    reaction = ChemicalReaction(
        id="sodium-chloride-redox-test",
        name="Sodium chloride redox model",
        reactants=(
            StoichiometricSpecies(sodium, 2),
            StoichiometricSpecies(chlorine, 1),
        ),
        products=(StoichiometricSpecies(sodium_chloride, 2),),
        reaction_type=ReactionType.REDOX,
        provenance="Test fixture for oxidation-state accounting.",
        oxidation_state_changes=(
            OxidationStateChange(
                11, sodium.identity, sodium_chloride.identity, 0, 1
            ),
            OxidationStateChange(
                17, chlorine.identity, sodium_chloride.identity, 0, -1
            ),
        ),
    )

    analysis = analyze_redox(reaction)
    validated = ChemicalReactionEngine([reaction]).reactions[0]

    assert analysis.status == "redox"
    assert analysis.electrons_lost == 2
    assert analysis.electrons_gained == 2
    assert analysis.balanced is True
    assert analysis.reducing_agents == ("Na",)
    assert analysis.oxidizing_agents == ("Cl₂",)
    assert validated.validation_status == "validated"


def test_redox_is_unknown_when_oxidation_state_metadata_is_absent():
    api = _api()
    reaction = api.chemical_engine.reactions[0]

    analysis = analyze_redox(reaction)

    assert analysis.status == "unknown"
    assert analysis.electrons_lost is None
    assert analysis.electrons_gained is None


def test_catalog_can_auto_balance_a_reaction_before_registration():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")
    water = api.species_from_formula("H₂O")
    unbalanced = ChemicalReaction(
        id="balanced-on-registration",
        name="Water equation balancing test",
        reactants=(
            StoichiometricSpecies(hydrogen, 1),
            StoichiometricSpecies(oxygen, 1),
        ),
        products=(StoichiometricSpecies(water, 1),),
        reaction_type=ReactionType.SYNTHESIS,
        provenance="Test fixture for opt-in equation balancing.",
    )
    engine = ChemicalReactionEngine([])

    registered = engine.register_reaction(unbalanced, auto_balance=True)

    assert registered.equation == "2H₂ + O₂ → 2H₂O"
    assert registered.validation_status == "validated"
    assert engine.reactions == (registered,)


def test_catalog_rejects_unbalanced_reaction_without_explicit_auto_balance():
    api = _api()
    unbalanced = ChemicalReaction(
        id="must-not-auto-balance",
        name="Unbalanced water equation",
        reactants=(
            StoichiometricSpecies(api.species_from_formula("H₂"), 1),
            StoichiometricSpecies(api.species_from_formula("O₂"), 1),
        ),
        products=(StoichiometricSpecies(api.species_from_formula("H₂O"), 1),),
        reaction_type=ReactionType.SYNTHESIS,
        provenance="Test fixture for reaction validation.",
    )

    with pytest.raises(ReactionValidationError, match="atom conservation failed"):
        ChemicalReactionEngine([unbalanced])


def test_engine_supports_single_species_reactant_models():
    api = _api()
    peroxide = api.species_from_formula("H₂O₂")
    water = api.species_from_formula("H₂O")
    oxygen = api.species_from_formula("O₂")
    decomposition = ChemicalReaction(
        id="peroxide-decomposition-test",
        name="Peroxide decomposition model",
        reactants=(StoichiometricSpecies(peroxide, 2),),
        products=(
            StoichiometricSpecies(water, 2),
            StoichiometricSpecies(oxygen, 1),
        ),
        reaction_type=ReactionType.DECOMPOSITION,
        provenance="Test fixture for multi-product stoichiometry.",
    )
    engine = ChemicalReactionEngine([decomposition])

    result = engine.simulate([SpeciesAmount(peroxide, 2)])

    assert result.reaction_extent_moles == 1
    assert [item.species.formula for item in result.products] == ["H₂O", "O₂"]
    assert [item.moles for item in result.products] == [2, 1]
    assert sum(item.mass_grams for item in result.products) == pytest.approx(
        2 * peroxide.molar_mass, rel=1e-9
    )
    assert result.mass_balance_valid is True
    assert result.input_mass_grams == pytest.approx(result.output_mass_grams)


def test_elemental_api_uses_only_explicit_model_species_to_preserve_compatibility():
    api = _api()

    result = api.simulate_elements(
        [
            ReactantAmount(1, 4),
            ReactantAmount(8, 3),
        ]
    )

    assert result.reaction.id == "water-synthesis"
    assert result.reaction.equation == "2H₂ + O₂ → 2H₂O"
    assert result.products[0].species.formula == "H₂O"
    assert result.products[0].moles == 2
    assert result.limiting_reactants == (
        api.species_from_formula("H₂").identity,
    )
    assert result.excess_reactants[api.species_from_formula("O₂").identity] == pytest.approx(0.5)
    assert result.support == ReactionSupport.CONDITIONS_UNKNOWN


def test_elemental_api_refuses_to_guess_molecular_forms_for_unsupported_mixtures():
    api = _api()

    with pytest.raises(UnsupportedReactionError):
        api.simulate_species(
            [
                SpeciesAmount(api.species_from_formula("H"), 2),
                SpeciesAmount(api.species_from_formula("O"), 1),
            ]
        )


def test_verified_reaction_status_requires_scientific_references():
    api = _api()
    base = api.chemical_engine.reactions[0]
    claimed_verified = replace(
        base,
        scientific_verification_status=ScientificVerificationStatus.SOURCE_VERIFIED,
        references=(),
    )

    with pytest.raises(ReactionValidationError, match="requires scientific references"):
        ChemicalReactionEngine([claimed_verified])


def test_legacy_reaction_results_include_unverified_source_warning():
    api = _api()
    result = api.simulate_species(
        [
            SpeciesAmount(api.species_from_formula("H₂"), 2),
            SpeciesAmount(api.species_from_formula("O₂"), 1),
        ],
        reaction_id="water-synthesis",
    )

    assert any(
        "no external scientific source verification" in warning
        for warning in result.warnings
    )


def test_formula_parser_accepts_all_118_periodic_table_elements():
    api = _api()

    assert len(api._elements) == 118
    for atomic_number, element in ELEMENTS_BY_NUMBER.items():
        species = api.species_from_formula(element.symbol)
        assert species.composition == {atomic_number: 1}


def test_json_recipe_directory_loads_and_validates_reactions(tmp_path):
    api = _api()
    elements = {
        number: ElementRecord(
            atomic_number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.atomic_mass),
        )
        for number, element in api._elements.items()
    }
    recipe = {
        "id": "json-water-recipe",
        "name": "Water recipe test",
        "reaction_type": "synthesis",
        "reactants": [
            {"formula": "H₂", "coefficient": 2, "phase": "gas"},
            {"formula": "O₂", "coefficient": 1, "phase": "gas"},
        ],
        "products": [
            {"formula": "H₂O", "coefficient": 2, "phase": "liquid"},
        ],
        "conditions": {"temperature_min_kelvin": 400},
        "provenance": "Automated test fixture; not a scientific source.",
    }
    (tmp_path / "water.json").write_text(json.dumps(recipe), encoding="utf-8")

    catalog = ReactionCatalog.from_directory(tmp_path, elements)
    engine = ChemicalReactionEngine.from_directory(tmp_path, elements)

    assert len(catalog.reactions) == 1
    assert catalog.reactions[0].equation == "2H₂(g) + O₂(g) → 2H₂O(l)"
    assert catalog.reactions[0].validation_status == "validated"
    assert catalog.reactions[0].reactants[0].species.phase == "gas"
    assert engine.reactions[0].products[0].species.phase == "liquid"


def test_json_recipe_directory_supports_opt_in_auto_balancing(tmp_path):
    api = _api()
    elements = {
        number: ElementRecord(
            atomic_number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.atomic_mass),
        )
        for number, element in api._elements.items()
    }
    recipe = {
        "id": "json-auto-balanced",
        "name": "Auto balance recipe test",
        "reactants": [
            {"formula": "H₂", "coefficient": 1},
            {"formula": "O₂", "coefficient": 1},
        ],
        "products": [{"formula": "H₂O", "coefficient": 1}],
        "provenance": "Automated test fixture.",
        "auto_balance": True,
    }
    (tmp_path / "water.json").write_text(json.dumps(recipe), encoding="utf-8")

    catalog = ReactionCatalog.from_directory(tmp_path, elements)

    assert catalog.reactions[0].equation == "2H₂ + O₂ → 2H₂O"


def test_json_recipe_directory_rejects_unknown_fields(tmp_path):
    api = _api()
    elements = {
        number: ElementRecord(
            atomic_number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.atomic_mass),
        )
        for number, element in api._elements.items()
    }
    (tmp_path / "invalid.json").write_text(
        json.dumps({"id": "bad", "unexpected": True}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Unknown recipe fields"):
        ReactionCatalog.from_directory(tmp_path, elements)


def test_species_phase_aliases_are_normalized_and_rendered():
    api = _api()
    gas = api.species_from_formula("H₂", phase="g")
    liquid = api.species_from_formula("H₂O", phase="Liquid")

    assert gas.phase == "gas"
    assert liquid.phase == "liquid"


def test_laboratory_api_loads_configured_recipe_directory(tmp_path):
    base_api = _api()
    recipe = {
        "id": "configured-recipe-test",
        "name": "Configured recipe test",
        "reaction_type": "synthesis",
        "reactants": [
            {"formula": "H₂", "coefficient": 2},
            {"formula": "O₂", "coefficient": 1},
        ],
        "products": [{"formula": "H₂O", "coefficient": 2}],
        "provenance": "Automated test fixture.",
    }
    (tmp_path / "configured.json").write_text(
        json.dumps(recipe),
        encoding="utf-8",
    )
    api = ReactionAPI(
        base_api._elements,
        reaction_recipe_directory=tmp_path,
    )

    reaction_ids = {reaction.id for reaction in api.chemical_engine.reactions}

    assert "configured-recipe-test" in reaction_ids
    assert len(reaction_ids) == 16


def test_json_recipe_resolves_redox_participants_by_formula(tmp_path):
    api = _api()
    elements = {
        number: ElementRecord(
            atomic_number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.atomic_mass),
        )
        for number, element in api._elements.items()
    }
    recipe = {
        "id": "json-redox-recipe",
        "name": "Redox recipe parser test",
        "reaction_type": "redox",
        "reactants": [
            {"formula": "Na", "coefficient": 2},
            {"formula": "Cl₂", "coefficient": 1},
        ],
        "products": [{"formula": "NaCl", "coefficient": 2}],
        "oxidation_state_changes": [
            {
                "atomic_number": 11,
                "reactant_formula": "Na",
                "product_formula": "NaCl",
                "initial_state": 0,
                "final_state": 1,
            },
            {
                "atomic_number": 17,
                "reactant_formula": "Cl₂",
                "product_formula": "NaCl",
                "initial_state": 0,
                "final_state": -1,
            },
        ],
        "provenance": "Automated test fixture.",
    }
    (tmp_path / "redox.json").write_text(json.dumps(recipe), encoding="utf-8")

    engine = ChemicalReactionEngine.from_directory(tmp_path, elements)
    analysis = analyze_redox(engine.reactions[0])

    assert analysis.electrons_lost == 2
    assert analysis.electrons_gained == 2
    assert analysis.balanced is True


def test_exact_temperature_condition_is_assessed_without_other_requirements():
    api = _api()
    original = next(
        item for item in api.chemical_engine.reactions
        if item.id == "water-synthesis"
    )
    reaction = replace(
        original,
        conditions=ReactionConditions(temperature_kelvin=600),
    )
    engine = ChemicalReactionEngine([reaction])
    reactants = [
        SpeciesAmount(api.species_from_formula("H₂"), 4),
        SpeciesAmount(api.species_from_formula("O₂"), 2),
    ]

    satisfied = engine.simulate(
        reactants,
        condition_observation=ReactionConditionObservation(
            temperature_kelvin=600,
        ),
    )
    failed = engine.simulate(
        reactants,
        condition_observation=ReactionConditionObservation(
            temperature_kelvin=500,
        ),
    )
    unknown = engine.simulate(reactants)

    assert satisfied.support == ReactionSupport.CONDITIONS_SATISFIED
    assert failed.support == ReactionSupport.CONDITIONS_NOT_SATISFIED
    assert failed.reaction_extent_moles == 0
    assert unknown.support == ReactionSupport.CONDITIONS_UNKNOWN


def test_simulate_normalizes_the_input_mixture_only_once(monkeypatch):
    api = _api()
    engine = api.chemical_engine
    normalize = engine._normalize_mixture
    calls = 0

    def counted_normalize(mixture):
        nonlocal calls
        calls += 1
        return normalize(mixture)

    monkeypatch.setattr(engine, "_normalize_mixture", counted_normalize)
    engine.simulate(
        [
            SpeciesAmount(api.species_from_formula("H₂"), 4),
            SpeciesAmount(api.species_from_formula("O₂"), 2),
        ],
        reaction_id="water-synthesis",
    )

    assert calls == 1
