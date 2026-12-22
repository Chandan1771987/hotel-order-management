class MenuItem < ApplicationRecord
  has_one_attached :avatar
  has_many :orders, dependent: :restrict_with_error

  validates :name, presence: true
  validates :price, numericality: { greater_than_or_equal_to: 0 }

  def web_json
    {id: id,
     text: name
    }
  end
end
