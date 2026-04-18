var jsonFields = document.querySelectorAll(".json-field");
jsonFields.forEach((field) => {
    var ugly = document.getElementById(field.id).value;
    var obj = JSON.parse(ugly);
    var pretty = JSON.stringify(obj, undefined, 2);
    document.getElementById(field.id).value = pretty;
});
