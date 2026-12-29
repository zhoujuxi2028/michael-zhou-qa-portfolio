// 仅为 postman-collection 4 的动态变量提供旧名称，不修改全局 Faker 实例。
const { faker: f } = require('@faker-js/faker/locale/en')
const categories = ['abstract', 'animals', 'business', 'cats', 'city', 'food', 'nightlife', 'fashion', 'people', 'nature', 'sports', 'transport']
const pictures = Object.fromEntries(categories.map(category =>
  [category, () => f.image.urlLoremFlickr({ category })]))

module.exports = {
  ...f,
  address: { ...f.location, streetName: f.location.street },
  name: { ...f.person, findName: f.person.fullName },
  phone: { phoneNumberFormat: () => f.helpers.replaceSymbols('###-###-####') },
  datatype: { ...f.datatype, number: f.number.int, uuid: f.string.uuid },
  random: { arrayElement: f.helpers.arrayElement, word: f.lorem.word, alphaNumeric: f.string.alphanumeric },
  commerce: { ...f.commerce, color: f.color.human },
  company: {
    ...f.company, companyName: f.company.name,
    companySuffix: () => f.helpers.arrayElement(['Inc', 'LLC', 'Group', 'Ltd']),
    bs: f.company.buzzPhrase, bsAdjective: f.company.buzzAdjective,
    bsBuzz: f.company.buzzVerb, bsNoun: f.company.buzzNoun
  },
  finance: { ...f.finance, account: f.finance.accountNumber, mask: () => '***' + f.string.numeric(4) },
  image: { ...f.image, ...pictures, imageUrl: f.image.url },
  internet: { ...f.internet, userName: f.internet.username, color: () => f.color.rgb() }
}
