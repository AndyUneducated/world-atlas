/** The reading layer (M312, docs/engineering.md §4): the one way the site reads where a card belongs, what its state
 * or region does differently (M315: ./region.ts), its colour,
 * its mark, a person's line and place in a list, its names and its type's name, what kind and type of card it is, a number
 * and a date. Components import from here
 * and never read the fields behind these functions (./raw.ts); scripts/check-reading-layer.mjs and `tsc` hold them
 * to it, and scripts/site-test.mjs runs every reader over every card of the built data. */
export { acrossLabel, ancestorsOf, holdsNoLand, issuerOf, isWithin, lineage, nearestAbove, ownParent, ownState, parentOf, pathLabel, seatOf, spansOf, stateOf, whereOf, type Where } from "./belong";
export { isShared, landName, offMap, partyUnitWords, regionOf, regionsOf, roadClass, roadClasses, sharedLands, stationService, unitWords, type UnitWord } from "./region";
export { extentOf, isA, typeOf } from "./kind";
export { emblemsAs, resultLine } from "./line";
export { seatedPeople } from "./seats";
export { displayName, nameIn, namesOf, otherName, shortName, typeHeading, typeName, type Named } from "./names";
export { accentColor, ATLAS_COLOR } from "./colour";
export { flagOf, fliesFlagOf, hasFlag, isCompany, logoOf, markOf, pictureOf, withFlag, type FlagSpec, type Mark, type MarkType } from "./mark";
export { careerOf, headLine, partyOf, personPost, personPostSince, personRank, personSeats, type CareerLine } from "./person";
export {
  formatDate, formatDistance, formatDuration, formatNumber, formatPopulation, formatQuantity, formatQuantityRange, formatSpan, formatUsd, formatWhen, parseDate,
  quantity, scaleNumber, unitName, yearOf, type DateStyle, type DateValue, type Unit,
} from "./format";
