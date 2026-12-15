import math
from numbers import Real


class U_Quantity:
	def __init__(self, si_value, dimensions, unit_powers, unit_definitions):
		self.si_value = si_value
		self.dimensions = {base: exponent for base, exponent in dimensions.items() if exponent != 0}
		self.unit_powers = {name: exponent for name, exponent in unit_powers.items() if exponent != 0}
		self.unit_definitions = {name: unit_definitions[name] for name in self.unit_powers}
		self.base_order = ["kg", "m", "s", "A", "K", "mol", "cd"]
		self.significant_digits = 10
		self.equality_tolerance = 1e-12

	def __repr__(self):
		return f"{self.display_value():.{self.significant_digits}g}[{self.powers_label(self.unit_powers)}]"

	def scale(self):
		total_scale = 1
		for name, exponent in self.unit_powers.items():
			unit_scale, _ = self.unit_definitions[name]
			total_scale *= unit_scale ** exponent
		return total_scale

	def display_value(self):
		return self.si_value / self.scale()

	def with_value(self, si_value):
		return U_Quantity(si_value, self.dimensions, self.unit_powers, self.unit_definitions)

	def to(self, unit):
		unit = self.require_unit(unit)
		self.require_same_dimensions(unit, "convert")
		return U_Quantity(self.si_value, self.dimensions, unit.unit_powers, unit.unit_definitions)

	def value_in(self, unit):
		unit = self.require_unit(unit)
		self.require_same_dimensions(unit, "convert")
		return self.si_value / unit.scale()

	def si(self):
		ordered_dimensions = dict(sorted(self.dimensions.items(), key=lambda item: self.base_order.index(item[0])))
		base_definitions = {base: (1, {base: 1}) for base in ordered_dimensions}
		return U_Quantity(self.si_value, self.dimensions, ordered_dimensions, base_definitions)

	def __bool__(self):
		return self.si_value != 0

	def __float__(self):
		if self.dimensions:
			raise ValueError(f"cannot use {self!r} as a plain number")
		return float(self.si_value)

	def __add__(self, other):
		other = self.as_quantity(other)
		self.require_same_dimensions(other, "add")
		return self.with_value(self.si_value + other.si_value)

	def __radd__(self, other):
		return self + other

	def __sub__(self, other):
		return self + (-self.as_quantity(other))

	def __rsub__(self, other):
		return (-self) + other

	def __neg__(self):
		return self.with_value(-self.si_value)

	def __mul__(self, other):
		if isinstance(other, U_Quantity):
			return self.combine(other, 1)
		if isinstance(other, Real):
			return self.with_value(self.si_value * other)
		return NotImplemented

	def __rmul__(self, other):
		return self * other

	def __truediv__(self, other):
		if isinstance(other, U_Quantity):
			return self.combine(other, -1)
		if isinstance(other, Real):
			return self.with_value(self.si_value / other)
		return NotImplemented

	def __rtruediv__(self, other):
		if not isinstance(other, Real):
			return NotImplemented
		inverted_dimensions = {base: -exponent for base, exponent in self.dimensions.items()}
		inverted_powers = {name: -exponent for name, exponent in self.unit_powers.items()}
		return U_Quantity(other / self.si_value, inverted_dimensions, inverted_powers, self.unit_definitions)

	def __pow__(self, exponent):
		if not isinstance(exponent, int):
			raise ValueError("a unit can only be raised to a whole number")
		powered_dimensions = {base: power * exponent for base, power in self.dimensions.items()}
		powered_units = {name: power * exponent for name, power in self.unit_powers.items()}
		return U_Quantity(self.si_value ** exponent, powered_dimensions, powered_units, self.unit_definitions)

	def __eq__(self, other):
		if not isinstance(other, U_Quantity) or self.dimensions != other.dimensions:
			return False
		return math.isclose(self.si_value, other.si_value, rel_tol=self.equality_tolerance)

	def __lt__(self, other):
		return self.si_value < self.comparable(other).si_value

	def __le__(self, other):
		return self.si_value <= self.comparable(other).si_value

	def __gt__(self, other):
		return self.si_value > self.comparable(other).si_value

	def __ge__(self, other):
		return self.si_value >= self.comparable(other).si_value

	def combine(self, other, exponent_sign):
		combined_dimensions = self.added_powers(self.dimensions, other.dimensions, exponent_sign)
		si_value = self.si_value * other.si_value ** exponent_sign
		if all(exponent == 0 for exponent in combined_dimensions.values()):
			return si_value
		combined_units = dict(self.unit_powers)
		for name, exponent in other.unit_powers.items():
			target_name = self.unit_measuring_same(other.unit_definitions[name]) or name
			combined_units[target_name] = combined_units.get(target_name, 0) + exponent_sign * exponent
		combined_definitions = {**other.unit_definitions, **self.unit_definitions}
		return U_Quantity(si_value, combined_dimensions, combined_units, combined_definitions)

	def unit_measuring_same(self, definition):
		_, wanted_dimensions = definition
		if not wanted_dimensions:
			return None
		for name in self.unit_powers:
			_, dimensions = self.unit_definitions[name]
			if dimensions == wanted_dimensions:
				return name
		return None

	def added_powers(self, first_powers, second_powers, exponent_sign):
		combined_powers = dict(first_powers)
		for name, exponent in second_powers.items():
			combined_powers[name] = combined_powers.get(name, 0) + exponent_sign * exponent
		return combined_powers

	def as_quantity(self, value):
		if isinstance(value, U_Quantity):
			return value
		if isinstance(value, Real):
			return U_Quantity(value, {}, {}, {})
		raise ValueError(f"cannot mix a quantity with {type(value).__name__}")

	def require_unit(self, unit):
		if not isinstance(unit, U_Quantity):
			raise ValueError(f"expected a unit such as m or km/h, got {unit!r}")
		return unit

	def comparable(self, other):
		other = self.as_quantity(other)
		self.require_same_dimensions(other, "compare")
		return other

	def require_same_dimensions(self, other, action):
		if self.dimensions != other.dimensions:
			raise ValueError(f"cannot {action} {self.dimension_text()} and {other.dimension_text()}")

	def dimension_text(self):
		return self.powers_label(self.si().unit_powers) if self.dimensions else "a plain number"

	def powers_label(self, powers):
		numerator = [self.power_text(name, exponent) for name, exponent in powers.items() if exponent > 0]
		denominator = [self.power_text(name, -exponent) for name, exponent in powers.items() if exponent < 0]
		numerator_text = "*".join(numerator) or "1"
		if not denominator:
			return numerator_text
		denominator_text = "*".join(denominator)
		if len(denominator) > 1:
			denominator_text = f"({denominator_text})"
		return f"{numerator_text}/{denominator_text}"

	def power_text(self, name, exponent):
		return name if exponent == 1 else f"{name}^{exponent}"


def create_unit(name, scale, **dimensions):
	return U_Quantity(scale, dimensions, {name: 1}, {name: (scale, dimensions)})


class U_Unit(U_Quantity):
	def __init__(self, definition, name=None):
		if isinstance(definition, U_Quantity):
			si_value, dimensions = definition.si_value, definition.dimensions
		elif isinstance(definition, Real):
			si_value, dimensions = definition, {}
		else:
			raise ValueError("unit needs a quantity or a number, for example newton = unit(kg*m/s^2)")
		self.definition = definition
		self.has_given_name = name is not None
		unit_name = str(name) if self.has_given_name else "unnamed unit"
		super().__init__(si_value, dimensions, {unit_name: 1}, {unit_name: (si_value, dimensions)})

	def named_by_assignment(self, variable_name):
		if self.has_given_name:
			return self
		return U_Unit(self.definition, variable_name)


def build_units():
	si_prefixes = {
		"T": 1e12, "G": 1e9, "M": 1e6, "k": 1e3, "h": 1e2,
		"d": 1e-1, "c": 1e-2, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12,
	}
	prefixable_units = {
		"m": (1, {"m": 1}),
		"g": (1e-3, {"kg": 1}),
		"s": (1, {"s": 1}),
		"A": (1, {"A": 1}),
		"K": (1, {"K": 1}),
		"mol": (1, {"mol": 1}),
		"N": (1, {"kg": 1, "m": 1, "s": -2}),
		"J": (1, {"kg": 1, "m": 2, "s": -2}),
		"W": (1, {"kg": 1, "m": 2, "s": -3}),
		"Hz": (1, {"s": -1}),
		"Pa": (1, {"kg": 1, "m": -1, "s": -2}),
		"C": (1, {"A": 1, "s": 1}),
		"V": (1, {"kg": 1, "m": 2, "s": -3, "A": -1}),
		"ohm": (1, {"kg": 1, "m": 2, "s": -3, "A": -2}),
		"F": (1, {"kg": -1, "m": -2, "s": 4, "A": 2}),
		"H": (1, {"kg": 1, "m": 2, "s": -2, "A": -2}),
		"T": (1, {"kg": 1, "s": -2, "A": -1}),
		"Wb": (1, {"kg": 1, "m": 2, "s": -2, "A": -1}),
		"L": (1e-3, {"m": 3}),
		"eV": (1.602176634e-19, {"kg": 1, "m": 2, "s": -2}),
		"bar": (1e5, {"kg": 1, "m": -1, "s": -2}),
	}
	energy = {"kg": 1, "m": 2, "s": -2}
	power = {"kg": 1, "m": 2, "s": -3}
	pressure = {"kg": 1, "m": -1, "s": -2}
	speed = {"m": 1, "s": -1}
	other_units = {
		"cd": (1, {"cd": 1}),
		"min": (60, {"s": 1}),
		"h": (3600, {"s": 1}),
		"day": (86400, {"s": 1}),
		"week": (604800, {"s": 1}),
		"year": (31557600, {"s": 1}),
		"t": (1000, {"kg": 1}),
		"lb": (0.45359237, {"kg": 1}),
		"oz": (0.028349523125, {"kg": 1}),
		"inch": (0.0254, {"m": 1}),
		"ft": (0.3048, {"m": 1}),
		"yd": (0.9144, {"m": 1}),
		"mile": (1609.344, {"m": 1}),
		"nmi": (1852, {"m": 1}),
		"au": (1.495978707e11, {"m": 1}),
		"ly": (9.4607304725808e15, {"m": 1}),
		"pc": (3.0856775814913673e16, {"m": 1}),
		"ha": (1e4, {"m": 2}),
		"acre": (4046.8564224, {"m": 2}),
		"kn": (1852 / 3600, speed),
		"mph": (0.44704, speed),
		"cal": (4.184, energy),
		"kcal": (4184, energy),
		"Wh": (3600, energy),
		"kWh": (3.6e6, energy),
		"MWh": (3.6e9, energy),
		"hp": (745.6998715822702, power),
		"atm": (101325, pressure),
		"psi": (6894.757293168361, pressure),
		"mmHg": (133.322387415, pressure),
		"rpm": (1 / 60, {"s": -1}),
		"rad": (1, {}),
		"deg": (math.pi / 180, {}),
	}
	units = {}
	for base_name, (base_scale, dimensions) in prefixable_units.items():
		units[base_name] = create_unit(base_name, base_scale, **dimensions)
		for prefix, prefix_scale in si_prefixes.items():
			prefixed_name = prefix + base_name
			units[prefixed_name] = create_unit(prefixed_name, prefix_scale * base_scale, **dimensions)
	for name, (scale, dimensions) in other_units.items():
		units[name] = create_unit(name, scale, **dimensions)
	return units


UNITS = build_units()

CLASSES = {
	"unit": U_Unit
}
