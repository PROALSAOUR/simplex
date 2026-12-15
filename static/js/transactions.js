// هذه الدالة تعمل بصفحة عرض الطلب وعرض الفاتورة للتبديل بين قوائم العرض والتعديل

function setupDetailsEdit() {

    const detailsElements = document.querySelectorAll(".details");

    if (!detailsElements.length) return;

    detailsElements.forEach(function (details) {

        const lists = details.querySelectorAll(".details-list");

        if (lists.length < 2) return;

        const editButtons = details.querySelectorAll(".edit-btn");

        // تحديد ما إذا كانت قائمة التعديل تحتوي على أخطاء
        const editList = Array.from(lists).find(list =>
            list.querySelector(".has-error")
        );

        // إظهار قائمة التعديل تلقائياً عند وجود أخطاء
        lists.forEach(function (list, index) {
            list.hidden = editList
                ? list !== editList
                : index !== 0;
        });

        editButtons.forEach(function (button) {

            button.addEventListener("click", function () {

                const currentList = button.closest(".details-list");

                if (!currentList) return;

                const targetList = Array.from(lists).find(
                    list => list !== currentList
                );

                if (!targetList) return;

                currentList.hidden = true;
                targetList.hidden = false;

            });

        });

    });
}

setupDetailsEdit();

// ===============================================================================