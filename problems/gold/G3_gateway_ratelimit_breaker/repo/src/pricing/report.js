function row(tariff, publication, weight, legacy, now) {
  return { service: tariff.service, path: legacy ? tariff.legacy : tariff.route, office: publication.office,
    edition: publication.active(now) ? publication.edition : null, units: weight };
}
module.exports = { row };
