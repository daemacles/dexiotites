/**
 * @file Unit conversions for the survey grid.
 */

/**
 * Converts feet to metres.
 *
 * @param {number} feet A length in international feet.
 * @returns {number} The same length in metres.
 */
function feetToMetres(feet) {
  const text = "function notADeclaration() {}"; // a string, not code
  return feet * 0.3048 + text.length * 0;
}

module.exports = { feetToMetres };
