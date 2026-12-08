import math
from numbers import Real


class U_Quantity:
	def __init__(self, si_value, dimensions, label, scale):
		self.si_value = si_value
		self.dimensions = {base: exponent for base, exponent in dimensions.items() if exponent != 0}
		self.label = label
		self.scale = scale
		self.base_order = ["kg", "m", "s", "A", "K", "mol", "cd"]
		self.significant_digits = 10
		self.equality_tolerance = 1e-12

	def __repr__(self):
		return f"{self.display_value():.{self.significant_digits}g}[{self.label}]"

	def display_value(self):
		return self.si_value / self.scale

	def to(self, unit):
		self.require_same_dimensions(unit, "convert")
		return U_Quantity(self.si_value, self.dimensions, unit.label, unit.scale)

	def value_in(self, unit):
		self.require_same_dimensions(unit, "convert")
		return self.si_value / unit.scale

	def si(self):
		return U_Quantity(self.si_value, self.dimensions, self.si_label(), 1)

	def __add__(self, other):
		other = self.as_quantity(other)
		self.require_same_dimensions(other, "add")
		return U_Quantity(self.si_value + other.si_value, self.dimensions, self.label, self.scale)

	def __radd__(self, other):
		return self.as_quantity(other) + self

	def __sub__(self, other):
		return self + (-self.as_quantity(other))

	def __rsub__(self, other):
		return self.as_quantity(other) + (-self)

	def __neg__(self):
		return U_Quantity(-self.si_value, self.dimensions, self.label, self.scale)

	def __mul__(self, other):
		if isinstance(other, U_Quantity):
			return self.combine(other, 1, "*")
		if isinstance(other, Real):
			return U_Quantity(self.si_value * other, self.dimensions, self.label, self.scale)
		return NotImplemented

	def __rmul__(self, other):
		return self * other

	def __truediv__(self, other):
		if isinstance(other, U_Quantity):
			return self.combine(other, -1, "/")
		if isinstance(other, Real):
			return U_Quantity(self.si_value / other, self.dimensions, self.label, self.scale)
		return NotImplemented

	def __rtruediv__(self, other):
		if not isinstance(other, Real):
			return NotImplemented
		inverted_dimensions = {base: -exponent for base, exponent in self.dimensions.items()}
		label = f"1/{self.wrapped(self.label)}"
		return U_Quantity(other / self.si_value, inverted_dimensions, label, 1 / self.scale)

	def __pow__(self, exponent):
		if not isinstance(exponent, int):
			raise ValueError("a unit can only be raised to a whole number")
		powered_dimensions = {base: power * exponent for base, power in self.dimensions.items()}
		label = f"{self.wrapped(self.label)}^{exponent}"
		return U_Quantity(self.si_value ** exponent, powered_dimensions, label, self.scale ** exponent)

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

	def combine(self, other, exponent_sign, operator_symbol):
		combined_dimensions = dict(self.dimensions)
		for base, exponent in other.dimensions.items():
			combined_dimensions[base] = combined_dimensions.get(base, 0) + exponent_sign * exponent
		if exponent_sign > 0:
			si_value = self.si_value * other.si_value
			scale = self.scale * other.scale
		else:
			si_value = self.si_value / other.si_value
			scale = self.scale / other.scale
		if all(exponent == 0 for exponent in combined_dimensions.values()):
			return si_value
		label = f"{self.label}{operator_symbol}{self.wrapped(other.label)}"
		return U_Quantity(si_value, combined_dimensions, label, scale)

	def as_quantity(self, value):
		if isinstance(value, U_Quantity):
			return value
		if isinstance(value, Real):
			return U_Quantity(value, {}, "", 1)
		raise ValueError(f"cannot mix a quantity with {type(value).__name__}")

	def comparable(self, other):
		other = self.as_quantity(other)
		self.require_same_dimensions(other, "compare")
		return other

	def require_same_dimensions(self, other, action):
		if not isinstance(other, U_Quantity):
			raise ValueError(f"cannot {action} {self.dimension_text()} and {type(other).__name__}")
		if self.dimensions != other.dimensions:
			raise ValueError(f"cannot {action} {self.dimension_text()} and {other.dimension_text()}")

	def dimension_text(self):
		return self.si_label() or "a plain number"

	def si_label(self):
		ordered_dimensions = sorted(self.dimensions.items(), key=lambda item: self.base_order.index(item[0]))
		numerator = [self.power_text(base, exponent) for base, exponent in ordered_dimensions if exponent > 0]
		denominator = [self.power_text(base, -exponent) for base, exponent in ordered_dimensions if exponent < 0]
		if not denominator:
			return "*".join(numerator)
		return f"{'*'.join(numerator) or '1'}/{self.wrapped('*'.join(denominator))}"

	def power_text(self, base, exponent):
		return base if exponent == 1 else f"{base}^{exponent}"

	def wrapped(self, label):
		return f"({label})" if any(symbol in label for symbol in "*/^") else label


def create_unit(label, scale, **dimensions):
	return U_Quantity(scale, dimensions, label, scale)


def U_unit(label, quantity):
	if not isinstance(quantity, U_Quantity):
		raise ValueError("unit needs a quantity, for example unit(\"mile\", 1609.344[m])")
	return U_Quantity(quantity.si_value, quantity.dimensions, str(label), quantity.si_value)


UNITS = {
	"m": create_unit("m", 1, m=1),
	"km": create_unit("km", 1000, m=1),
	"cm": create_unit("cm", 0.01, m=1),
	"mm": create_unit("mm", 0.001, m=1),
	"kg": create_unit("kg", 1, kg=1),
	"g": create_unit("g", 0.001, kg=1),
	"s": create_unit("s", 1, s=1),
	"min": create_unit("min", 60, s=1),
	"h": create_unit("h", 3600, s=1),
	"A": create_unit("A", 1, A=1),
	"K": create_unit("K", 1, K=1),
	"mol": create_unit("mol", 1, mol=1),
	"cd": create_unit("cd", 1, cd=1),
	"N": create_unit("N", 1, kg=1, m=1, s=-2),
	"J": create_unit("J", 1, kg=1, m=2, s=-2),
	"W": create_unit("W", 1, kg=1, m=2, s=-3),
	"Hz": create_unit("Hz", 1, s=-1),
	"Pa": create_unit("Pa", 1, kg=1, m=-1, s=-2),
}

FUNCTIONS = {
	"unit": U_unit
}
