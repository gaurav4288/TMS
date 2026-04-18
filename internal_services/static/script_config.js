$(document).ready(function () {
	function loadQueries(configName) {
		document.title = `${configName}`;
		document.getElementById("table_div").innerHTML = `
            <div class="custom-container mt-5">
            <table id="queries-table" class="table table-striped table-bordered">
                <thead class="thead-dark">
                    <tr></tr>
                </thead>
                <tbody></tbody>
            </table>
        </div>
        `;
		$.get(`config_versions/?config=${configName}`, function (response) {
			var queriesTable = $("#queries-table tbody");

			var tableHeaders = [
				"Serial No.",
				"Version Name",
				"Last Modified On",
				"Last Modified By",
			];
			if (!response.status) {
				alert(`Error! : ${response.error}`);
			} else {
				var headerRow = $("<tr></tr>");
				tableHeaders.forEach(function (header) {
					headerRow.append($("<th></th>").text(header));
				});
				$("#queries-table thead").append(headerRow);
				response.queries.forEach(function (query, index) {
					var row = $("<tr></tr>");
					var serialCell = $("<td></td>").text(index + 1);
					var versionCell = $("<td></td>").append(
						$("<a></a>")
							.text(query.config_version)
							.attr(
								"href",
								`update_config/${configName}/${query.config_version}`,
							),
					);
					var modifiedOnCell = $("<td></td>").text(query.last_modified_on);
					var modifiedByCell = $("<td></td>").text(query.last_modified_by);

					row.append(serialCell, versionCell, modifiedOnCell, modifiedByCell);
					queriesTable.append(row);
				});
				$("#queries-table").DataTable({
					paging: false,
					order: [[2, "desc"]],
				});
			}
		});
	}
	window.loadQueries = loadQueries;

	function showDeleteModal(configName) {
		$("#confirm-delete-modal").modal("show");
		var csrftoken = document.querySelector("[name=csrfmiddlewaretoken]").value;
		$("#confirm-delete")
			.off("click")
			.on("click", function () {
				$.ajax({
					url: `revert_config/?config_type=${configName}`,
					type: "DELETE",
					beforeSend: function (xhr, settings) {
						xhr.setRequestHeader("X-CSRFToken", csrftoken);
					},
					success: function (response) {
						if (response.status) {
							alert("Current Config successfully reverted to previous version");
							loadQueries(configName);
							$("#confirm-delete-modal").modal("hide");
						} else {
							alert("Error reverting config: " + response.error);
						}
					},
					error: function (xhr, status, error) {
						alert("An error occurred while processing your request: " + error);
					},
					complete: function () {
						$("#confirm-delete-modal").modal("hide");
					},
				});
			});
	}
	Window.showDeleteModal = showDeleteModal;

	const getFormDataButton = document.getElementById("getFormData");

	getFormDataButton.addEventListener("click", function () {
		const configName = document.getElementById("configName").value;

		if (configName) {
			loadQueries(configName);

			document.getElementById("revertDiv").style.display = "flex";
		} else {
			alert("Please enter a valid a Team.");
		}
	});

	const pre_config_version =
		document.getElementById("pre_config_version").value;
	if (pre_config_version) {
		document.getElementById("configName").value = pre_config_version;
		loadQueries(pre_config_version);
		document.getElementById("revertDiv").style.display = "flex";
	}

	const revertConfigButton = document.getElementById("revertConfig");
	revertConfigButton.addEventListener("click", function () {
		const configName = document.getElementById("configName").value;
		showDeleteModal(configName);
	});
	const confirmationReasonInput = document.getElementById(
		"confirmation-reason",
	);
	const deleteButton = document.getElementById("confirm-delete");

	confirmationReasonInput.addEventListener("input", function () {
		const confirmation = confirmationReasonInput.value;
		if (confirmation == "revert to previous version") {
			deleteButton.disabled = false;
		} else {
			deleteButton.disabled = true;
		}
	});
});
