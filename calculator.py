"""All the money maths. Fixed rules only: no AI, no UI, no network."""
import tomllib
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path

from errors import InputError


@cache
def load_rules(path=Path(__file__).with_name("rules.toml")):
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), ROUND_HALF_UP)


def percent(rate, amount):
    return money(Decimal(str(rate)) * amount / 100)


@dataclass(frozen=True)
class Line:
    part: str
    material: str
    part_cost: float
    labour: float
    paint: float
    paint_material: float | None = None  # None: the bill does not split paint


@dataclass(frozen=True)
class LineResult:
    part: str
    material: str
    part_cost: Decimal
    labour: Decimal
    paint: Decimal
    part_rate: float
    part_rule_cut: Decimal  # what the rule takes off before zero dep
    part_cut: Decimal  # what is really taken off
    paint_material: Decimal
    paint_is_split: bool
    paint_rule_cut: Decimal
    paint_cut: Decimal

    @property
    def total(self):
        return self.part_cost + self.labour + self.paint

    @property
    def you_pay(self):
        return self.part_cut + self.paint_cut

    @property
    def insurer_pays(self):
        return self.total - self.you_pay


@dataclass(frozen=True)
class Claim:
    lines: list[LineResult]
    deductible: Decimal  # the amount really taken, never more than the approved bill

    @property
    def total(self):
        return sum((l.total for l in self.lines), Decimal(0))

    @property
    def insurer_pays(self):
        return sum((l.insurer_pays for l in self.lines), Decimal(0)) - self.deductible

    @property
    def you_pay(self):
        return self.total - self.insurer_pays


def metal_rate(age_months, rules):
    for limit, rate in rules["metal_by_age"]["bands"]:
        if age_months <= limit:
            return rate
    return rules["metal_by_age"]["older"]


def default_deductible(engine_cc, rules):
    d = rules["deductible"]
    return d["small"] if engine_cc <= d["up_to_cc"] else d["large"]


def _assess_line(line, age_months, zero_dep, rules):
    amounts = [line.part_cost, line.labour, line.paint, line.paint_material or 0]
    if not all(Decimal(str(a)).is_finite() and a >= 0 for a in amounts):
        raise InputError("err_negative", part=line.part)
    part_cost, labour, paint, split = map(money, amounts)
    if split > paint:
        raise InputError("err_paint_split", part=line.part)

    if line.material == "metal":
        rate = metal_rate(age_months, rules)
    elif line.material in rules["depreciation"]:
        rate = rules["depreciation"][line.material]
    elif not line.material and not part_cost:
        rate = 0  # labour or paint only
    else:
        raise InputError("err_no_material", part=line.part)

    is_split = line.paint_material is not None
    paint_material = split if is_split else percent(rules["paint"]["material_share"], paint)
    part_rule_cut = percent(rate, part_cost)
    paint_rule_cut = percent(rules["paint"]["depreciation"], paint_material)
    part_covered = zero_dep and line.material not in rules["zero_dep"]["not_covered"]
    return LineResult(
        line.part, line.material, part_cost, labour, paint, rate,
        part_rule_cut, Decimal(0) if part_covered else part_rule_cut,
        paint_material, is_split,
        paint_rule_cut, Decimal(0) if zero_dep else paint_rule_cut,
    )


def assess(lines, age_months, zero_dep, deductible, rules):
    results = [_assess_line(line, age_months, zero_dep, rules) for line in lines]
    approved = sum((r.insurer_pays for r in results), Decimal(0))
    return Claim(results, min(money(deductible), approved))


@dataclass(frozen=True)
class Year:
    no_claim: int  # NCB % at this renewal if you do not claim
    claim: int  # NCB % at this renewal if you claim now
    lost: Decimal


@dataclass(frozen=True)
class Choice:
    payout: Decimal
    years: list[Year]

    @property
    def ncb_lost(self):
        return sum((y.lost for y in self.years), Decimal(0))

    @property
    def gain(self):
        return self.payout - self.ncb_lost


def claim_or_pay(payout, ncb, od_premium, ncb_protected, rules):
    """Assumes a constant own-damage premium (before NCB) and no other claims."""
    slabs = rules["ncb"]["slabs"]
    if ncb not in slabs:
        raise InputError("err_ncb", names=", ".join(map(str, slabs)))
    now, top = slabs.index(ncb), len(slabs) - 1
    after_claim = now if ncb_protected else 0
    years = []
    for i in range(rules["ncb"]["years"]):
        without, with_claim = slabs[min(now + 1 + i, top)], slabs[min(after_claim + i, top)]
        years.append(Year(without, with_claim, percent(without - with_claim, money(od_premium))))
    return Choice(money(payout), years)
